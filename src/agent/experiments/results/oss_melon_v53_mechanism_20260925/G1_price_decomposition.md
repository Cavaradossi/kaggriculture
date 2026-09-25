# What the melon-versus-v53 gap is made of (8 paired clusters, band 7264-7271, 0 errors)

Prices are a property of the **pairing**, not of the winner. Realized price per unit, season average:

| item | melon vs population | melon vs pipe18 | melon vs v53 | the opponent's own price in the same game |
|---|---|---|---|---|
| MILK | 141.8 | 137.2 | **110.9** | population 142.6 / v53 **112.1** |
| WOOL | 98.9 | 103.5 | **87.9** | population 95.3 / v53 **86.0** |

Both sides of the melon-v53 game take the same ~22% milk and ~12% wool price cut, and the price
trough moves earlier (melon's cheapest milk days: d21-26 against population, **d16-21** against
v53). So this is a shared book being pushed down by two aggressive sellers, not one package
puncturing the other.

Inside the pairing the winner is decided on the spend side, not the selling side:

| side | cash | sell revenue | units sold | spend | of which hire / seed / animal |
|---|---|---|---|---|---|
| melon | 104,458 | 136,074 | 1,724 | -34,615 | -5,152 / -6,578 / -7,275 |
| v53 | 106,467 | 136,105 | 1,665 | -32,638 | -5,092 / -6,642 / -7,275 |

Revenue gap +31, spend gap -1,977, cash gap -2,009; the three close. Against population and
pipe18 melon's revenue is 18.7k and 10.8k higher, but that is the pairing's book level, not a
demonstrated edge of melon's.

Consequences taken: the wheat squeeze (melon layer 27) was the wrong knob and G2 said so with a
paired difference of -260 (sd 3,089 over 8 clusters) against v53 and exactly 0 in 8/8 clusters
against population. The next lever this points at is not "counter melon" but **not buying capacity
into a book whose price is already contested**, which is a spend-side mechanism and has to be tested
as such (paired, >=3 bands, so SE falls below 600) before anything is built.

Instrument note: the first attempt at this table printed all zeros because it matched display names
against staged payload names, so both sides resolved to the same seat bucket. The numbers above come
from the version that reads `left`/`right` per game. Recorded because the same namespace slip has
produced a wrong conclusion earlier in this project.
