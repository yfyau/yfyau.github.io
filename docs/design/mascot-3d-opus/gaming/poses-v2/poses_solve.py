"""Pose math for poses_build. Input is the frozen fit, no search at build time."""
import importlib.util
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True


def load(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, '..', *path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


V = load('f18_solve', 'f18-test-v2', 'f18_solve.py')
import solve as S
import bee_build as bb
from solve import ap, rot, nrm, X, Z

with open(os.path.join(HERE, '..', 'f18-test-v2', 'pose.json')) as file:
    F18 = json.load(file)
SPACE, CAM = F18['space'], F18['cam']
TIP = SPACE / 2 + 2.355


def leg(sd, H, q):
    """The F18 legs, plus independent ankle lift and shoe pitch."""
    if 'liftL' not in q:
        return V.leg(sd, H, q)
    sign = 1 if sd == 'L' else -1
    hip = ap(H, [sign * bb.LX, 0, .86])
    ankle = np.array([*(hip[:2] + q['step' + sd]), .26 + q['lift' + sd]])
    axis = nrm(ankle - hip)
    distance = np.linalg.norm(ankle - hip)
    yaw = rot(Z, q['toe' + sd])
    pole = yaw @ np.array([0, -1, .35])
    pole = nrm(pole - axis * (pole @ axis))
    knee = (hip + ankle) / 2 + pole * np.sqrt(max(0, .30**2 - (distance / 2)**2))
    base = rot(Z, q['toe' + sd] / 2)
    down = np.array([0., 0., -1.])
    rotations = (S.swing_to(down, nrm(knee - hip)) @ base,
                 S.swing_to(down, nrm(ankle - knee)) @ base,
                 yaw @ rot(X, q['pitch' + sd]))
    return dict(R=rotations, P=(hip, knee, ankle), reach=distance / .60)


def free_right(C, f):
    """Upper arm and forearm directions in chest space. Palm roll and wrist in degrees."""
    mirror = np.array([-1, 1, 1])
    upper, fore = (bb.EL - bb.SH) * mirror, (bb.WR - bb.EL) * mirror
    chest = C[:3, :3]
    sh = ap(C, bb.SH * mirror)
    u = nrm(chest @ (f['up'] * mirror))
    v = nrm(chest @ (f['fore'] * mirror))
    el = sh + u * np.linalg.norm(upper)
    wr = el + v * np.linalg.norm(fore)
    arm = S.swing_to(nrm(chest @ upper), u) @ chest
    straight = S.swing_to(nrm(arm @ fore), v) @ arm
    hand = rot(v, f['roll']) @ straight
    bend = rot(hand[:, 1], f['wrist'])
    rotations = (arm, rot(v, f['roll'] / 2) @ straight, bend @ hand)
    return dict(R=rotations, P=(sh, el, wr),
                reach=np.linalg.norm(wr - sh) / (np.linalg.norm(upper) + np.linalg.norm(fore)))


def arms(q, C):
    if q['hands'] == 2:
        return V.arms(q, C)
    d, g = V.grips(q)
    base = nrm(-S.FWD - d * (-S.FWD @ d))
    left = V.arm('L', C, g['L'], d, rot(d, q['swL']) @ base, q['poleL'])
    return {'L': left, 'R': free_right(C, q['free'])}
