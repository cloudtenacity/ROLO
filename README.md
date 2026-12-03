<div align="center">
  <h1>Robot Only Looks Once: Advancing ERP-Native Open-Vocabulary Panoramic Referring Segmentation for Embodied Target Acquisition and Inspection</h1>
  <p><strong>Yunxiao Yang<sup>1</sup>, Kai Luo<sup>2</sup>, Haoran Lin<sup>2</sup>, Di Wen<sup>3</sup>, Ruiping Liu<sup>3</sup>, Kunyu Peng<sup>3</sup>, and Kailun Yang<sup>1,2</sup></strong></p>
  <p>
    <sup>1</sup> College of Integrated Circuits, Hunan University, China<br>
    <sup>2</sup> School of Artificial Intelligence and Robotics and the National Engineering Research Center of Robot Visual Perception and Control Technology, Hunan University, China<br>
    <sup>3</sup> Institute for Anthropomatics and Robotics, Karlsruhe Institute of Technology, Germany
  </p>
  <p><a href="https://arxiv.org/pdf/2612.04024">Paper (PDF)</a> &nbsp;·&nbsp; <a href="https://cloudtenacity.github.io/ROLO/">Project page</a> &nbsp;·&nbsp; <a href="https://huggingface.co/datasets/yxyang35/OV-PanoReferSeg">Dataset</a> &nbsp;·&nbsp; <a href="https://huggingface.co/yxyang35/OV-PRS">Weights</a></p>
  <img src="docs/teaser.png" alt="Robot Only Looks Once overview, from single-panorama referring segmentation to inspection target acquisition." width="920">
</div>

## Repository layout

| Path | Purpose |
| --- | --- |
| [`ov_prs/training/`](ov_prs/training/) | Proposal and alignment training, then ranker training |
| [`ov_prs/feature_cache/`](ov_prs/feature_cache/) | Precompute PanoWorld features |
| [`ov_prs/`](ov_prs/) | Inference, evaluation, and model setup |

## Install

Use Linux with an NVIDIA GPU. Run the commands from the repository root.

```bash
conda env create -f environment.yml
conda activate ov-prs
python -m pip install torch==2.7.0 torchvision==0.22.0 --index-url https://download.pytorch.org/whl/cu126
python -m pip install -r requirements.txt
```

Transformers downloads the initial Mask2Former and CLIP weights on first use. For PanoWorld-Hstar, follow the upstream setup and point to its checkout and downloaded checkpoint. [PanoWorld paper](https://arxiv.org/abs/2605.13169) · [PanoWorld setup](https://github.com/wcpcp/PanoWorld#environment-setup)

```bash
export PANOWORLD_REPO=/path/to/PanoWorld
export PANOWORLD_MODEL=/path/to/PanoWorld_Hstar
```

If the loader reports legacy tensor names, convert the Hstar checkpoint and update its path.

```bash
python -m ov_prs.prepare_panoworld_checkpoint "$PANOWORLD_MODEL" checkpoints/PanoWorld_Hstar_fixed
export PANOWORLD_MODEL="$PWD/checkpoints/PanoWorld_Hstar_fixed"
```

## Pretrained checkpoints

Download the [OV-PRS checkpoints](https://huggingface.co/yxyang35/OV-PRS) for inference and evaluation under CC BY-NC 4.0.

```bash
hf download yxyang35/OV-PRS --revision e391a824d67a113b4fc3f29d04c98cafb8a2805a --local-dir checkpoints/ov-prs
(cd checkpoints/ov-prs && sha256sum -c SHA256SUMS)
```

| Paper stage | Code setting | Released checkpoint |
| --- | --- | --- |
| Stage 1. Spatial grounding | `TRAIN_STAGE=0` | `stage0/best/` |
| Stage 2. Dual-path alignment | `TRAIN_STAGE=1` for mapper warm-up, then `TRAIN_STAGE=2` | `stage2/best/` |
| Stage 3. Ranker training | `ov_prs.training.trainv1_stage3` | `ranker.pt` |

## Train and evaluate

Get the annotations and masks from [OV-PanoReferSeg](https://huggingface.co/datasets/yxyang35/OV-PanoReferSeg). Download the original panoramas from [APRS](https://huggingface.co/datasets/FudanCVL/APRS_dataset) and link them into the benchmark by `aprs_filename`.

```bash
hf download yxyang35/OV-PanoReferSeg OV-PanoReferSeg.zip --repo-type dataset --local-dir downloads
unzip downloads/OV-PanoReferSeg.zip -d data
hf download FudanCVL/APRS_dataset --repo-type dataset \
  --revision 3ca204ff83b74286c04fab90aa6bedc042cf173e \
  --include 'train/*' --include 'test/*' --local-dir APRS_dataset
python -m ov_prs.prepare_dataset --aprs-root APRS_dataset --data-root data
```

Keep the APRS image directory available while using the generated links. Set `OVPRS_DATA_ROOT` if you use a directory other than `data/`. Each of `base_train`, `base_test`, `novel_test`, and `ood` follows this layout.

```text
data/<split>/annotations.csv
data/<split>/data/<category>/original/<unique_name>.<image extension>
data/<split>/data/<category>/mask/<unique_name>.png
```

The CSV has `unique_name`, `category`, `description`, and `target_word` columns.

Precompute the PanoWorld features, then evaluate the released weights.

```bash
python -m ov_prs.feature_cache.cash_panoworld
python -m ov_prs.evaluate --checkpoint-dir checkpoints/ov-prs --no_vis
```

Use the same feature cache to train from scratch.

```bash
TRAIN_STAGE=0 python -m ov_prs.training.trainv1_stage1_2
TRAIN_STAGE=1 python -m ov_prs.training.trainv1_stage1_2
TRAIN_STAGE=2 python -m ov_prs.training.trainv1_stage1_2
python -m ov_prs.training.trainv1_stage3 --stage all
python -m ov_prs.evaluate --no_vis
```

Training runs for the configured number of epochs and reports the same evaluation metrics. It saves each epoch under `outputs/stage{0,1,2}/epochN/` and `outputs/stage3/epochN.pt`. Later stages and evaluation use the final checkpoints by default. The loader also supports existing `stage0/best` and `stage2/best` directories.

To evaluate a specific set of checkpoints, put the selected proposal and alignment directories at `stage0/final/` and `stage2/final/` under a separate root and place the selected ranker file there as `ranker.pt`. Pass that root to `ov_prs.evaluate` or `ov_prs.inference_pipeline` with `--checkpoint-dir`. Use the same proposal and alignment checkpoints that were used to collect the ranker's training features.

## Inference

Run inference with `--checkpoint-dir` set to the downloaded checkpoint directory. Pass `outputs` to use the checkpoints produced by training.

```bash
python -m ov_prs.inference_pipeline \
  --input /path/to/panorama.jpg \
  --query "the red fire extinguisher" \
  --checkpoint-dir checkpoints/ov-prs
```

For video input, use `--mode video` and pass an ERP video to `--input`.
