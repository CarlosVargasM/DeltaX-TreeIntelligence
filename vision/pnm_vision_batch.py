"""Offline batch inference for DeltaX PNM native crown crops using original PeopleOps model revisions.
No credentials, automatic downloads, species fabrication, or external image uploads.
"""
import os
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
import argparse, hashlib, json, math, zipfile
from pathlib import Path
from io import BytesIO
from PIL import Image
import numpy as np

MODELS={'sam':{'id':'facebook/sam3','revision':'3c879f39826c281e95690f02c7821c4de09afae7'},'dino':{'id':'facebook/dinov3-vits16-pretrain-lvd1689m','revision':'114c1379950215c8b35dfcd4e90a5c251dde0d32'}}
def digest(b):return hashlib.sha256(b).hexdigest()
def file_digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read_image(z,rec):
    data=z.read(rec['path'])
    if digest(data)!=rec['sha256']:raise ValueError('Hash mismatch: '+rec['candidate_id'])
    with Image.open(BytesIO(data)) as im:
        if im.mode!='RGB' or im.size!=(rec['width_px'],rec['height_px']):raise ValueError('Invalid image geometry')
        return im.copy()
def validate(z):
    manifest=json.loads(z.read('manifest.json'))
    if manifest['schema']!='deltax-pnm-vision-input-v1':raise ValueError('Unexpected input contract')
    rows=manifest['crops']
    if len(rows)!=manifest['eligible_crops'] or len({x['candidate_id'] for x in rows})!=len(rows):raise ValueError('Invalid candidate list')
    for row in rows:read_image(z,row)
    return manifest
def local_snapshot(root,expected_revision):
    root=root.resolve(strict=True)
    if root.name!=expected_revision:raise ValueError('Expected pinned Hugging Face snapshot directory: '+expected_revision)
    if not (root/'config.json').is_file() or not list(root.glob('*.safetensors')):raise ValueError('Authorized local model snapshot required')
    files=sorted(root.glob('*.safetensors'))
    return str(root),{p.name:file_digest(p) for p in files}
def rle(mask):
    flat=mask.astype(np.uint8).reshape(-1)
    edges=np.diff(np.pad(flat,(1,1)).astype(np.int8))
    return [[int(a),int(b-a)] for a,b in zip(np.flatnonzero(edges==1),np.flatnonzero(edges==-1))]
def run(args):
    with zipfile.ZipFile(args.input) as z:
        manifest=validate(z)
        if args.verify_only:
            print(json.dumps({'validated_crops':len(manifest['crops']),'input_sha256':file_digest(args.input),'inference_executed':False}))
            return
        if not (args.sam or args.dino):raise ValueError('Provide authorized local SAM3 and/or DINOv3 weights')
        if args.output is None:raise ValueError('Output directory required')
        args.output.mkdir(parents=True,exist_ok=False)
        import torch
        from transformers import Sam3Model, Sam3Processor, AutoModel, AutoImageProcessor
        device='cuda' if torch.cuda.is_available() else 'cpu'
        runmeta={'source':'DeltaX PeopleOps original model family and pinned revision','input_sha256':file_digest(args.input),'input_crops':len(manifest['crops']),'device':device,'models':{},'species_assignment':None,'status':'started'}
        (args.output/'run.json').write_text(json.dumps(runmeta,indent=2))
        if args.sam:
            root,weights=local_snapshot(args.sam,MODELS['sam']['revision'])
            model=Sam3Model.from_pretrained(root,local_files_only=True,use_safetensors=True).to(device).eval()
            proc=Sam3Processor.from_pretrained(root,local_files_only=True)
            runmeta['models']['sam']={**MODELS['sam'],'weight_sha256':weights,'prompt':args.prompt,'score_threshold':args.score_threshold,'mask_threshold':args.mask_threshold}
            with (args.output/'sam.jsonl').open('x') as out:
                for rec in manifest['crops']:
                    im=read_image(z,rec);w,h=im.size
                    inputs=proc(images=im,text=args.prompt,return_tensors='pt').to(device)
                    with torch.inference_mode():
                        output=model(**inputs)
                        result=proc.post_process_instance_segmentation(output,threshold=args.score_threshold,mask_threshold=args.mask_threshold,target_sizes=[(h,w)])[0]
                    cx,cy=map(math.floor,rec['center_pixel_xy'])
                    predictions=[]
                    for box,score,mask in zip(result['boxes'],result['scores'],result['masks']):
                        arr=mask.detach().cpu().numpy().reshape(h,w)>0
                        predictions.append({'score':float(score),'box_xyxy_native_px':box.detach().cpu().tolist(),'area_pixels':int(arr.sum()),'contains_candidate_center':bool(arr[cy,cx]),'mask_rle_row_major':rle(arr)})
                    row={'candidate_id':rec['candidate_id'],'image_sha256':rec['sha256'],'native_shape_hw':[h,w],'status':'segmented' if predictions else 'no_detection','segments':predictions,'species':None}
                    out.write(json.dumps(row,allow_nan=False)+'\n');out.flush()
            del model,proc
            if device=='cuda':torch.cuda.empty_cache()
        if args.dino:
            root,weights=local_snapshot(args.dino,MODELS['dino']['revision'])
            proc=AutoImageProcessor.from_pretrained(root,local_files_only=True,trust_remote_code=False)
            model=AutoModel.from_pretrained(root,local_files_only=True,trust_remote_code=False,use_safetensors=True).to(device).eval()
            if model.config.model_type!='dinov3_vit':raise ValueError('DINOv3 ViT weights required')
            runmeta['models']['dino']={**MODELS['dino'],'weight_sha256':weights}
            with (args.output/'dino.jsonl').open('x') as out:
                for rec in manifest['crops']:
                    im=read_image(z,rec)
                    with torch.inference_mode():
                        v=model(**proc(images=im,return_tensors='pt').to(device)).pooler_output[0].detach().float().cpu().numpy()
                    if not np.isfinite(v).all() or np.linalg.norm(v)==0:raise ValueError('Invalid embedding')
                    out.write(json.dumps({'candidate_id':rec['candidate_id'],'image_sha256':rec['sha256'],'embedding':v.tolist(),'species':None},allow_nan=False)+'\n');out.flush()
            del model,proc
            if device=='cuda':torch.cuda.empty_cache()
        runmeta['status']='completed'
        expected={x['candidate_id'] for x in manifest['crops']}
        for key in runmeta['models']:
            path=args.output/(key+'.jsonl')
            rows=[json.loads(x) for x in path.read_text().splitlines()]
            assert len(rows)==len(expected) and {x['candidate_id'] for x in rows}==expected
            runmeta['models'][key]['results']=len(rows)
            runmeta['models'][key]['results_sha256']=file_digest(path)
        (args.output/'run.json').write_text(json.dumps(runmeta,indent=2,allow_nan=False)+'\n')
        print(json.dumps(runmeta,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--input',required=True,type=Path);p.add_argument('--output',type=Path)
    p.add_argument('--sam',type=Path);p.add_argument('--dino',type=Path)
    p.add_argument('--prompt',default='tree crown')
    p.add_argument('--score-threshold',type=float,default=.5);p.add_argument('--mask-threshold',type=float,default=.5)
    p.add_argument('--verify-only',action='store_true')
    a=p.parse_args();run(a)
