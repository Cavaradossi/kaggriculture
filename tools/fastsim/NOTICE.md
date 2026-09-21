# Vendored C++ engine port - offline research tooling ONLY

Source: Kaggle kernel `nikital7/4000x-environment-speedup-kaggriculture`
(notebook sha256 61b84df81f0e5348..., retrieved 2026-09-21T04:57Z), author
Nikita Lugovoy. Header-only C++17 port of kaggle_environments kaggriculture.

Modifications by this repository (2026-09-21):
- sim.hpp: added F_HINGE shape and switched CARROT/TOMATO/EGG below-target
  curves to the kaggle_environments 1.32.7 rule (u + 8*max(0,u-1)^2,
  CARROT below_target 1.00); shape() gained the T parameter. This restores
  bit-exactness against our pinned engine (author validated on 1.32.6).
- rollout.cpp: new file, batch episode oracle for screening.

Validation evidence: 18/18 traces step-for-step exact vs pinned 1.32.7
(15 built-in pairings + 3 real-agent streams), see
src/agent/experiments/results/fastsim_rollout_search_20260921/g0_*.

This code must never be imported by, or shipped inside, a submission package.
