import cadquery as cq
import numpy as np
solids=cq.importers.importStep('Follower.step').solids().vals()
assert len(solids)==19
for i,solid in enumerate(solids):
    v,f=solid.tessellate(.06,.16)
    np.savez('Follower'+str(i),v=[x.toTuple() for x in v],f=f)
