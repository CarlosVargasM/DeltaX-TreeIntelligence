# PNM vision pilot

Input: 503 6 cm native RGB crown patches from four Smithsonian 2023 orthophotos, privately retained. Central preparation and audit: https://github.com/CarlosVargasM/DeltaX-EarthEngine/blob/main/data/orthophotos/panama/pnm-vision-input-audit.json

The batch program runs original pinned PeopleOps SAM3 and DINOv3 snapshots in a local/offline environment, with one model loading per batch. SAM3 supplies candidate masks and DINOv3 supplies embeddings; species remains null until independent taxonomic references and validation exist. The included Colab notebook uses the user's approved Meta model access and free GPU if available, never publishing input photos or weights. No new satellite/orthophoto downloads.

Verified locally: all 503 PNG hashes and native dimensions; RLE round-trip; Python and notebook syntax. Real model inference is not verified: both pinned model URLs returned HTTP 401 GatedRepo; no local authorized weights or GPU were available in the workspace. No individual species is assigned.
