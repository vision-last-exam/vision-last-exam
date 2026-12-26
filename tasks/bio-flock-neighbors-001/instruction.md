In /workspace/input.mp4, track the 12 birds whose silhouettes are centered nearest these first-frame pixels (x,y), with (0,0) at top left: (854,638), (995,675), (1408,891), (1524,200), (2033,573), (2390,899), (2609,585), (2711,569), (2738,514), (2828,490), (2842,687), (2863,920).

For each bird in the listed order, sum over all frames the number of the other 11 birds whose silhouette centroids are within 450 pixels of its silhouette centroid (Euclidean distance, inclusive).

Write /workspace/answer.json as `{"totals": [<int>, ...]}`.

Give twelve nonnegative integer totals in the listed order. Each must be within 5 of its reference.
