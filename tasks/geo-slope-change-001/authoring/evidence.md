# Reconstruction and sensitivity

The visual task concerns one event footprint near the Nippes earthquake in August 2021. It reflects a real problem with emergency mapping. Weather and revisit times interrupt optical coverage. Post-event radar can provide complementary information, with different terrain effects and speckle. See the [rapid response study](https://doi.org/10.1007/s11069-023-06096-6). The two date pairs do not isolate the cause of each change. No specific damage diagnosis or label from the source inventory is requested.

## From source to answer

Use Python 3.11, NumPy and Pillow. In the commands below, run from the task directory and point ROOT to the directory holding these original files.

- Put [Bralet et al.](https://doi.org/10.5281/zenodo.14217051) Pre_event.tar.gz and Post_event.tar.gz directly in ROOT. Keep the published member order. The archive identifiers in that record are MD5 946bc0227b5d86bd005ae7ccafea1e36 and 0ce3753c6ac6facdff7e38ea90075c89. The builder reads the first 160 ascending-pass pairs, 5 and 17 August. Only this initial stream is required. The input TIFF digests for pair 523 are listed below.
- From [Sentinel-2 cloud-optimized GeoTIFFs](https://registry.opendata.aws/sentinel-2-l2a-cogs/) obtain B04.tif and B08.tif under each original directory S2A_18QWF_20210804_0_L2A and S2A_18QWF_20210814_0_L2A. Preserve these directory names under ROOT. The public S3 parent is https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/18/Q/WF/2021/8/ . The reader only needs the headers and corresponding 1024-pixel blocks.
- Radar images retain the first two channels from the source TIFFs. Their earlier median returns across the archive are −14.57 and −8.07 dB. The third, a geometry mask, is omitted. The two change planes have no static intensity channel. All 160 payloads have the same dimensions, PNG layout and byte length. Assignment uses sorted SHA-256 keys on the original IDs. The goal is to find the exact location among partly overlapping ground windows.
- The optical pixels were sampled on the grid of pair 523, then all source geotags were discarded. A second implementation parsed the TAR records and TIFF strips, recomputed all 5,242,880 radar values, and recovered each ID by matching the actual bytes without using the permutation. Independent Krüger-series projection into EPSG:32618 selected columns 9997–10118 and rows 5755–5882 of the original optical bands, zero based. It reproduced all 65,536 optical values and the link from 523 to 146. The nominal 10 m grid approximates a geographic grid. No hand outline or estimated response strength defines the key.

```sh
python3 authoring/rebuild.py "$ROOT" /tmp/rebuilt-slope
python3 authoring/replay.py environment/assets
```

The second command additionally needs OpenCV. It uses only published pixels. The SHA-256 hashes of the two uncompressed archive members are:

```
09b76678a5e3ed6c143ee13ea932a652bd5c44147c33de19ae01044f2ff3e5bd  Pre_event/S1_ASC_20210805/523.tif
f28e8e7a031fc4f22f42527f9d11ba6145bf541546b18dc0e7c8f5f61a5e7acd  Post_event/S1_ASC_20210817/523.tif
```

## What the pixels support

This location was selected during development for an interpretable radar change under broken cloud away from the large river bend used in the pilot. Agreement here does not measure accuracy on a random sample of locations. Direct correlations of red and near-infrared change with the two signed radar channels select 110, 110, 91 or 32. Unscreened vegetation change against the lower-return channel's absolute change picks 89. Using the two channels' signed difference as in the pilot picks 16.

Applying the cloud and shadow screen before comparing vegetation loss with the lower-return channel's absolute dB change puts 146 ahead of 132 and 50 at 0.286, 0.156 and 0.145 in the float replay. The sum of the absolute changes across both radar channels also selects 146 at 0.267, followed by 89 at 0.196. The integer Pillow replay in solution/solve.sh differs slightly in filtering and rounding. Both implementations have the same top two for the lower-return channel.

Six smoothing widths times three values of each of three brightness limits yield 162 of 162 first places for 146, with the smallest lead above 0.018. Leaving out each of sixteen 32-pixel squares in turn retains 146 in 15 cases. Omitting the upper-right square puts 128 first. The full square is included. This dependence on the upper-right cluster is an important limitation of the evidence. The controls and grid are sensitivity checks of the same observations.

## Comparison with a competing record

Record 36 is source window 484. Its grid is offset by (-64, -640) cells relative to the target, in east and south pixel coordinates. In the lower-channel replay its correlation is 0.144 versus 0.286 for 146. Using absolute change in both channels gives 0.139 versus 0.267. The largest coincident support for 146 is in the upper-right 32-pixel square. Its mean absolute radar change there is 4.50 dB in the lower-return channel versus 3.21 dB for 36.
