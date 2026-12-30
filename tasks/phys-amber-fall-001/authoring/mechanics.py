"""Short impulse followed by trapped-mass rotation and a governed return stroke."""
import numpy as np
from drop import *

FRAMES=64
OBSERVED=7
SUB=100
DT=.01/SUB
FIRST_OFFSET=-.04


def motions(obj):
    # Integrate the free arc at 100 microseconds per step. Pocket centers are
    # on the pivot line. The dry rocker is counterbalanced about its spindle.
    length=(FRAMES-1)*SUB+1
    time=FIRST_OFFSET+DT*np.arange(length)
    age=time-KICK/G
    contact=np.searchsorted(age,0)
    shape=obj['active'].shape
    record=np.zeros((FRAMES,*shape))
    event=np.full(shape,100.)
    omega=obj['angular']/obj['inertia']
    signed_mass_moment=obj['angular']/KICK
    theta=omega*age[contact]
    def acceleration(a):
        return (G*signed_mass_moment*np.cos(a)-K_SPRING*a)/obj['inertia']
    for i in range(contact,length):
        if age[i]>.117:
            break
        hit=(abs(theta)>=THETA)&(event==100)
        event[hit]=time[i]
        locked=event<100
        theta[locked]=np.sign(theta[locked])*THETA
        if i%SUB==0:
            record[i//SUB]=theta
        omega+=acceleration(theta)*DT
        theta+=omega*DT*(~locked)
    assert np.array_equal(event<100,obj['active'])
    # Capture pouches are lifted away behind the cowl. Powered cam recenters
    # the receiver and its attached wing once its own event is recorded.
    for i,a in enumerate(age[::SUB]):
        if a>.117:
            f=np.clip((a-.117)/.133,0,1)
            record[i]=np.sign(obj['angular'])*obj['active']*THETA*(1-f*f*(3-2*f))
    return dict(rotation=record,fracture=event,time=time[::SUB])


def inspect(r):
    return np.arange(OBSERVED)*N//OBSERVED+(r-4)
