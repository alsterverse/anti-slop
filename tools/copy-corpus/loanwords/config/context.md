# Lånord: vad svenskar skriver och vad maskiner försvenskar

## Fråga
Vilka engelska ord, uttryck och titlar skriver svenskar som de är i arbetslivet och vardagen, där en svensk översättning får texten att låta maskinskriven eller myndighetsmässig?

## Beslut den bär
Vilka par som går in i anti-slop-copy-sv: i regeln om lånord (mål 6), i mönsterlistan (`references/patterns.md`) och eventuellt i en kontroll i `copycheck_sv.py`. Tom Murray beslutar.

## Fastställt
- "open source" skrivs av svenska utvecklare; "öppen källkod" finns men är formellare. Korp: "open source" 4 874 träffar i FLASHBACK-DATOR.
- Korpusen i anti-slop (`tools/copy-corpus`): Claude skrev "e-post" 13 gånger i 54 svenska texter, människorna 2 gånger i 45.
- Räkningen görs av ett skript mot Språkbankens Korp (forum, bloggar, Twitter 2015 till 2017, dagstidningar 2015 till 2024, platsannonser 2024, myndighetstext). Agenterna föreslår kandidater; de räknar inte.

## Hypoteser
- H1: Det finns minst 50 par där engelskan dominerar i vardag och arbetsliv men svenskan i myndighetstext. Avgörs av Korp-andelen per register.
- H2: Försvenskningarna Claude väljer sammanfaller med Språkrådets ersättningsord. Avgörs av hur många ersättningsord som har låg andel i vardag och arbetsliv.
- H3: För en del par har svenskan vunnit (mejl, app), och där vore engelskan fel. Avgörs av skeptikerenheterna och Korp.
