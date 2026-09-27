"""Pinned legal-observation encoding, without reward/future/private-opponent inputs."""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from .common import ENGINE_HASH, digest

CROPS = ('WHEAT', 'CARROT', 'TOMATO', 'STRAWBERRY', 'MELON')
PRODUCTS = CROPS + ('EGG', 'MILK', 'WOOL', 'FERTILIZER')
ANIMALS = ('GOOSE', 'COW', 'SHEEP')
ITEMS = PRODUCTS + ANIMALS
QUADS = ('NW', 'NE', 'SW', 'SE')
KINDS = ('LOCKED', 'EMPTY', 'WEED', 'PLANT', 'COOP', 'PASTURE')
SHOPS = ('BAKERY', 'PIZZA_SHOP', 'BRUNCH_SPOT', 'YARN_STORE', 'ICE_CREAM_SHOP',
         'PET_CAFE', 'SMOOTHIE_SHOP', 'FARMERS_MARKET')
BASE = np.array([25, 35, 60, 120, 250, 50, 160, 200, 100], dtype=np.float32)


def number(value, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < minimum:
        raise ValueError(f'invalid numeric value {value!r}')
    return value


def quantities(obj, keys):
    if not isinstance(obj, dict) or set(obj) - set(keys):
        raise ValueError('invalid item map')
    return np.asarray([number(obj.get(k, 0)) for k in keys], dtype=np.float32)


def logcount(n):
    return math.log1p(number(n)) / math.log(101)


def public_row(row, step):
    if len(row) != 2:
        raise ValueError('not two seats')
    result = []
    for seat in (0, 1):
        obs = dict(row[seat]['observation'])
        other = row[1-seat]['observation']
        for key in ('farms', 'market', 'town', 'day', 'hour', 'step'):
            if key in obs and key in other and obs[key] != other[key]:
                raise ValueError('inconsistent shared observation')
            if key not in obs:
                obs[key] = other[key]
        if obs.get('player') != seat or obs['step'] != step:
            raise ValueError('seat or step mismatch')
        if obs['day'] != step // 24 or obs['hour'] != step % 24:
            raise ValueError('clock mismatch')
        result.append(obs)
    return result


def encode(obs):
    day, step, seat = obs['day'], obs['step'], obs['player']
    if any(type(obs[k]) is not int for k in ('day','hour','step','player')) or seat not in (0, 1) or step != day * 24 + obs['hour'] or not 0 <= step < 720:
        raise ValueError('invalid clock/seat')
    farms = obs['farms']
    if len(farms) != 2:
        raise ValueError('farm count')
    market, private = obs['market'], obs['private']
    if market.get('params'):
        raise ValueError('market override')
    if set(market['prices'])!=set(PRODUCTS) or set(market['inventory'])!=set(PRODUCTS):
        raise ValueError('incomplete market')
    prices = quantities(market['prices'], PRODUCTS) / BASE
    inv = (quantities(market['inventory'], PRODUCTS) - 10000) / 1000
    shops = Counter(obs['town']['unlocked_shops'])
    if set(shops) - set(SHOPS) or sum(shops.values()) > 8:
        raise ValueError('unknown/excess shops')
    g = [day/29, obs['hour']/23, step/719, seat, *prices, *inv,
         *[shops[k]/8 for k in SHOPS]]
    tiles, masks, units = [], [], []
    for f in (farms[seat], farms[1-seat]):
        if set(f['unlocked_quadrants']) - set(QUADS):
            raise ValueError('unknown quadrant')
        g += [number(f['money'])/1e5, logcount(len(f['hands'])), logcount(f['hires_today']),
              *[int(q in f['unlocked_quadrants']) for q in QUADS]]
        board = f['tiles']
        if len(board) != 10 or any(len(row) != 10 for row in board):
            raise ValueError('invalid board')
        a = np.zeros((100, 34), np.float32)
        mask = np.zeros_like(a, dtype=bool)
        for y, row in enumerate(board):
            for x, tile in enumerate(row):
                v, m = a[y*10+x], mask[y*10+x]
                v[:2] = x/9, y/9
                v[2+(int(y >= 5)*2+int(x >= 5))] = 1
                kind = 'EMPTY' if tile is None else tile if isinstance(tile, str) else tile['kind']
                if kind not in KINDS:
                    raise ValueError('unknown tile kind')
                v[6+KINDS.index(kind)] = 1
                if kind == 'PLANT':
                    for key in ('watered_today',):
                        if not isinstance(tile[key], bool):
                            raise ValueError('invalid plant boolean')
                    v[12+CROPS.index(tile['crop'])] = 1
                    lifespan = number(tile['max_lifespan_step'], -1)
                    fertilizer_until=number(tile['fertilized_until_day'],-1)
                    if tile['planted_day']>day:
                        raise ValueError('future plant age')
                    v[20:27] = [(day-number(tile['planted_day']))/30, tile['watered_today'],
                                number(tile['consecutive_unwatered'])/2, lifespan >= 0,
                                max(0, lifespan-step)/720 if lifespan >= 0 else 0,
                                fertilizer_until >= day,
                                max(0, fertilizer_until-day)/30]
                    m[[20, 22, 24, 26, 33]] = True
                    m[24] = lifespan >= 0
                    v[33] = number(tile['yield_units'])/10
                elif kind in ('COOP', 'PASTURE') and tile.get('animal'):
                    for key in ('fed_today','cared_today','fertilizer_available'):
                        if not isinstance(tile[key], bool):
                            raise ValueError('invalid animal boolean')
                    v[17+ANIMALS.index(tile['animal'])] = 1
                    if tile['placed_day']>day:
                        raise ValueError('future animal age')
                    v[27:33] = [(day-number(tile['placed_day']))/30,
                                number(tile['consecutive_unfed'])/2, tile['fed_today'],
                                tile['cared_today'], tile['fertilizer_available'],
                                number(tile.get('pending_care_bonus', 0))/2]
                    v[33] = number(tile['yield_units'])/10
                    m[[27, 28, 32, 33]] = True
        tiles.append(a)
        masks.append(mask)
        u = []
        for index, pos in enumerate([f['farmer'], *f['hands']]):
            if len(pos) != 2 or any(not isinstance(z, int) or not 0 <= z < 10 for z in pos):
                raise ValueError('invalid unit position')
            u.append([pos[0]/9, pos[1]/9, int(index == 0), logcount(index)])
        units.append(np.asarray(u, np.float32))
    shed = quantities(private['shed'], ITEMS)
    seeds = quantities(private['seeds'], CROPS)
    inventories = private['inventories']
    if len(inventories) != len(units[0]):
        raise ValueError('unit/inventory mismatch')
    bags = np.stack([quantities(i, ITEMS) for i in inventories])
    g += [(farms[seat]['money']-farms[1-seat]['money'])/1e5, *(shed/100),
          *(np.log1p(seeds)/math.log(1001)), *(bags.sum(0)/100), shed.sum()/100]
    result = dict(global_=np.asarray(g, np.float32), tiles=np.stack(tiles), tile_mask=np.stack(masks),
                  own_units=units[0], opp_units=units[1], bags=np.concatenate([units[0], bags/100], axis=1))
    if result['global_'].shape != (75,) or any(not np.isfinite(v).all() for v in result.values()):
        raise ValueError('nonfinite/invalid features')
    return result


def history(observations, t, seat):
    if t < 16:
        raise ValueError('insufficient history')
    rows = []
    for j in range(t-15, t+1):
        cur, prev = observations[j][seat], observations[j-1][seat]
        fs, old = cur['farms'], prev['farms']
        p = cur['private']
        rows.append([(fs[s]['money']-old[s]['money'])/10000 for s in (seat, 1-seat)] +
                    [(cur['market']['inventory'][k]-prev['market']['inventory'][k])/100 for k in PRODUCTS] +
                    list(quantities(cur['market']['prices'], PRODUCTS)/BASE) +
                    [sum(p['shed'].values())/100, sum(sum(b.values()) for b in p['inventories'])/100,
                     logcount(len(fs[seat]['hands'])), logcount(len(fs[1-seat]['hands'])),
                     cur['hour']/23, int(cur['day'] != prev['day'])])
    return np.asarray(rows, np.float32)


def remaining_margin(current_money, final_money, seat):
    return (final_money[seat]-final_money[1-seat])-(current_money[seat]-current_money[1-seat])


def validate_config(config):
    import importlib.util
    import importlib.metadata
    if importlib.metadata.version('kaggle-environments')!='1.32.7':
        raise ValueError('environment version drift')
    spec = importlib.util.find_spec('kaggle_environments')
    folder = Path(spec.origin).parent / 'envs/kaggriculture'
    if hashlib.sha256((folder/'kaggriculture.py').read_bytes()).hexdigest() != ENGINE_HASH:
        raise ValueError('engine pin drift')
    schema = json.loads((folder/'kaggriculture.json').read_text())['configuration']
    for key, item in schema.items():
        if key == 'seed':
            continue
        default = item.get('default') if isinstance(item, dict) else item
        if config.get(key, default) != default:
            raise ValueError(f'nondefault config {key}')


def informative_action(action):
    return bool(action and (action.get('market') or action.get('farmer', ['PASS']) != ['PASS'] or
                           any(h != ['PASS'] for h in action.get('hands', []))))


def action_shingles(steps):
    # Seat-invariant pair trajectory, with zero-information windows removed.
    tapes = []
    for seat in (0, 1):
        actions = [r[seat].get('action') for r in steps]
        shingles = set()
        for start in range(0, len(actions)-15, 4):
            block = actions[start:start+16]
            if not any(informative_action(a) for a in block):
                continue
            shingles.add(digest(block))
        tapes.append(sorted(shingles))
    return tapes


def extract_episode(episode):
    if episode['statuses'] != ['DONE', 'DONE'] or len(episode['steps']) != 720:
        raise ValueError('not a complete DONE720 episode')
    validate_config(episode['configuration'])
    observations = [public_row(row, i) for i, row in enumerate(episode['steps'])]
    for seat in (0, 1):
        if observations[-1][seat]['farms'][seat]['money'] != episode['rewards'][seat]:
            raise ValueError('terminal cash/reward mismatch')
    samples = []
    # Validate all observations, not just training anchors.
    for t, pair in enumerate(observations):
        for seat, obs in enumerate(pair):
            feat = encode(obs)
            if 20 <= obs['day'] <= 28 and obs['hour'] in (0, 6, 12, 18):
                feat['history'] = history(observations, t, seat)
                feat['target'] = remaining_margin([f['money'] for f in obs['farms']],episode['rewards'],seat)
                feat['meta'] = [obs['day'], obs['hour'], seat]
                samples.append(feat)
    if len(samples) != 72:
        raise ValueError('anchor count mismatch')
    result = {k: np.stack([s[k] for s in samples]) for k in ('global_', 'tiles', 'tile_mask', 'history', 'target', 'meta')}
    for key in ('own_units', 'opp_units', 'bags'):
        result[key] = np.concatenate([s[key] for s in samples])
        result[key+'_offsets'] = np.cumsum([0]+[len(s[key]) for s in samples])
    return result, action_shingles(episode['steps'])
