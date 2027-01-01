# Recovering connectivity from printed flowlines

## Source

The [query to the USGS Fabric service](https://api.water.usgs.gov/fabric/pygeoapi/collections/nhdflowline_network/items?bbox=-83.78,35.25,-83.39,35.62&limit=1000&properties=comid,hydroseq,dnhydroseq,fromnode,tonode&f=json) returned all 804 matching NHDPlusV2 features on 2026-12-28. The service returns full features that intersect the window. The task uses the connected component containing COMID 19736641. See [NOTICE](../NOTICE) for attribution, terms and the data model. Inlet and outlet designations apply to this selected area. The atlas is a controlled cartographic rendering using real geometry, with no claim about access on the ground.

Save that response as `source.json` outside the task. The response includes a variable timestamp. The builder checks the SHA-256 of the sorted features independently of the timestamp. The original response SHA-256 was 9069db2d9bd00b488acb582cd92b2e0833b4fd2e979bca22c7ece17f44d2821c. The scripts use Python 3.12, NumPy 2.3.5 and Pillow 13.0.0 for authoring. The supplied task needs no downloads to solve.

```sh
python3 authoring/build.py /path/to/source.json /tmp/new-atlas
diff -rq environment/assets /tmp/new-atlas/assets
cmp tests/gt.json /tmp/new-atlas/gt.json
python3 authoring/certificate.py
```

## Labels before raster inference

The source provides 625 reaches linking 609 distinct physical nodes, with 226 upstream sites, one outlet, and 17 independent cycles. The builder traverses main downstream identifiers in reverse to select records. It then uses both endpoint node IDs of every selected reach, including all branches and parallel edges. FromNode and ToNode yield the same adjacencies as the original endpoint coordinates. The ground truth removes each whole reach in turn, visits the remaining network from the outlet in either direction, and records the multi-site sets left outside. During clipping, both ends of each crossing retain the original reach identity. If the endpoints of a removed reach stay connected, all crossings along that reach have an alternate route. These two archive checks precede inference from the rendered images. File, row and column order assign numbers separately to red and green sites.

Restricting the map to a single downstream branch at every split would require an extra decision at 17 locations. A preliminary version that assigned sites by main reach alone was discarded. The final problem asks for connectivity through all branches and never asks which way to follow a current. The criterion concerns the represented network only.

## Reconstruction and checks

The authoring program tiles the local planar display, perturbs each sheet's coordinates by up to 20 pixels per axis, shuffles the sheets and turns them independently. A green crossing is placed on both sheets before this distortion. The possible 40-pixel mismatch follows directly. The sheet layout and cropping are controlled transformations.

The certificate reads the native image rasters. With one sheet fixed to remove overall rotation and translation, every exposed marked edge requires a neighboring sheet. Enumerating placements satisfying the mark order, position bounds, occupied cells and unused-sheet restrictions covers all connected assemblies. Exactly one survives, even at 60 pixels. Of 412 marked sides, 244 have multiple local candidates and 82 have a strictly closer wrong match by maximum crossing displacement. Only 26 sides have zero mismatch with their actual partner.

The joined graph contains 437,321 ink pixels, 437,393 within-sheet links and 420 joins. An iterative depth-first search detects links without a bypass and collects site membership below each such link. The 225 distinct qualifying sets agree exactly with the independent whole-reach closures. All 420 crossing decisions agree with the original reaches, including eight connections with a bypass. This agreement is checked for this rendering. Coarser maps and alternative pixel connectivity can change topology. The two graphs need only agree on these sets.

An earlier exercise asked only for isolated sets. The 225 sets saturate the bound of n−1 non-singleton clusters for n=226 leaves, so any spanning tree of the registered map gives the same family. The added crossing question distinguishes the actual network from a spanning tree. A check with the correct placement but only the colored points, joined by a Euclidean minimum spanning tree, recovered four of 225 sets and added 194 spurious ones. Changing four white pixels to black on sheet 101 can remove one seven-site set while preserving all colored points and the unique layout. The coordinates are (119,922), (121,923), (122,925) and (123,927), with zero-based column then row in the supplied orientation. This is a post hoc sensitivity check on the cartographic representation.

The markers do not contain station names or group labels. File order randomizes site indices. A single particular pair of sites isolated together already has 25,425 possibilities under uniform guessing of an unordered pair. The verifier compares the entire ordered family. A general graph algorithm is effective after registration. Manual difficulty and generalization beyond this map remain unmeasured.
