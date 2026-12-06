# Lost Ethereum — design

A first-person dig-burn-upgrade-automate game set in a landfill. Somewhere under eleven million pieces of
junk is the hardware wallet you threw out in 2016, with 7,500 ETH on it. Find it.

It is a game in the same genre as *Lost Bitcoin* (dig through a junkyard, burn scrap for coins, buy upgrades,
automate, check every USB stick). The world, names, art, text, music and numbers here are our own.

## The promise to the player

- **One clear goal, always on screen**: find *your* wallet stick and read it at the terminal. A progress card
  shows the seed-phrase words you have recovered and what the next step is. Nobody spends 25 minutes clearing
  the heap without knowing what wins.
- **The heap is physical and endless-feeling**: every piece can be picked up, thrown, vacuumed, magnetised,
  burned. A trash slope slides when you dig under it.
- **Every few minutes something gets better**: a bigger tank, a new layer, a gold piece, a juicy stick.
- **Never stuck**: an *I'm stuck* button, a pit lift, a grapple, slopes that never get too steep to climb, and
  light at every depth.

## Story

2016: you mined ether on a dorm-room GPU rig and moved the coins to a little hardware wallet. 2017: a
spring clean, a bin bag, the Gasworks Landfill. 2026: 7,500 ETH. The council won't let you dig, so you bought
the landfill. You don't remember your 12-word seed phrase, but you wrote the words down on everything you
owned back then — and you threw that out too.

## Core loop

1. **Dig**: take pieces off the heap (hands → vacuum → magnet → black hole → *The Merge*).
2. **Burn**: throw or blow them into **the Burner**. Every piece pays *gwei*. Pieces burned in quick
   succession build a **burn streak** multiplier. Gas cans give a fireball and a short *gas spike* bonus.
3. **Read**: USB sticks are never burned (the Burner spits them back once you own *Stick guard*). Read them
   at the **Stick reader**: duds, small change, encrypted jackpots, joke files, and **seed words**.
4. **Upgrade** at the **Scrap Exchange**: a skill tree with tabs *Player, Tools, Burner, Automation, Search,
   Factory, Stats*. Locked nodes say exactly what opens them.
5. **Automate**: drones, the helper robot **VAL**, scrap miners, then a full **factory** on the deck.
6. **Win**: recover all 12 words → the terminal derives your wallet's beacon → the **Tracker** leads you to the
   stick deep in the Old Harbour layer → read it → the ending. Then keep playing for 100 %.

## The heap

A 160 × 128 m pit. The surface is a field of half-metre columns. Each column knows its height; the piece on
top of it is decided by a hash of (column, depth), so the heap is effectively infinite without storing pieces.
Taking a piece lowers its column; neighbours steeper than ~45° slide in (trash avalanches). Loose pieces are
real rigid bodies. Pieces resting far from the player melt back into the heap so the physics count stays low.

| Layer | Depth | What's in it | What you need |
|---|---|---|---|
| 1 Household | 0 – 5 m | cans, boxes, bottles, toys, toasters | hands, vacuum |
| 2 Bulky | 5 – 11 m | tyres, microwaves, chairs, TVs, drums | suction 2 / muscles |
| 3 Heavy metal | 11 – 18 m | washers, fridges, engines, GPU rigs | turbo vacuum / magnet |
| 4 Car graveyard | 18 – 25 m | car doors, engine blocks, vending machines | eddy coil / hydraulics |
| 5 Old harbour | 25 – 32 m | anchors, cannons, barrels, the wreck of the *Genesis* | torch, black hole |

Deeper pieces are worth more. 1 in ~350 pieces is **golden** (×40, sparkles and a chime you can hear through
the heap). Deep layers have work lights and glowing debris so they are never pitch black.

## Specials in the heap

- **USB sticks** (three looks). Reading takes a few seconds per slot; up to 4 slots with *Multi-reader*.
  Results: dud, small change, joke file, encrypted (cracking animation, big payout), seed word.
- **Locked crates** (layer 2+): open with E. Loot scales with your income: gwei, robot parts, keys, shelter
  parts, seed words, free-upgrade vouchers.
- **Safes** (layer 3+): need a key or the cutting torch.
- **Robot parts** (head, arm, tread, core) → build VAL at the robot pad.
- **Cat food** → feed **Nonce**, the landfill cat (yes, you can pet her). Three tins and she moves into her
  house (+5 % on everything), five and she brings you a seed word, twelve and she has a kitten (another
  +5 %). After that every eighth tin earns a present: a key or an old gold coin.
- **The tray** by the Stick Reader catches small finds (sticks, cat food, robot parts) from the Burner, drones,
  miners and black holes, so nothing lies about on the deck. It holds 40 unread sticks and 10 tins; spares
  are burned for scrap, and seed words never depend on a stick that got burned.
- Crates and safes that **black holes and miners** reach are cracked where they are (safes use a key) and
  their loot goes to the tray, instead of piling up on the deck.
- **Trophies** (5): unburnable curiosities for the trophy shelf, each a small permanent bonus.

## Tools

| Tool | Unlock | Does |
|---|---|---|
| Hands | start | pick up (LMB), throw (hold LMB), put down (RMB), stash in backpack (F, double-tap to tip out) |
| Scrap vacuum | 200 | hold LMB to suck light pieces into the tank, RMB blows them out in a stream |
| Magnet | 12k | hold LMB to pull metal, even from under the surface; release to fling |
| Grapple | 2.5k | pulls you to where you aim |
| Cutting torch | 400k | cuts safes and the wreck |
| X-ray pulse (Q) | 4k | crates, sticks and gold glow through the heap |
| Black hole | 1.2M, after the Bulky layer | thrown singularity eats a sphere of the heap; bounces off the deck until it hits junk |
| The Merge | 400M, after the Old harbour | a beam from the sky swallows a whole crater into the Burner (RMB with the black hole) |

## Factory (deck, from ~45 min)

Build mode (B) on a 1 m grid with big arrows for input and output. Every building shows what it takes and
makes **per minute**, and faults point to the exact machine (click to fly the camera there).

Crane → Vault (keeps sticks, crates, gold) → Sorting gate (metal / plastic / other) → Shredder → Smelter /
Melt press → Rolling mill / Extruder → 3D printer (duck, rocket, piggy bank, tracks, robot eyes) → Assembler
(body, head) → Device plant (mini excavator, arcade cabinet, GPU) → Loading dock (sells) or **Tool forge**.

Tool forge projects: **Maw** stage 1 *Widemouth* (wide cone), stage 2 *Pressure tank* (5× tank), stage 3
*Tube mail* (full tanks fly to the Burner by themselves). Then the **Scrap Colossus**, a walker that eats the
heap and rockets the loads home.

## Juice checklist

Burner flames that grow with the streak and turn violet at max · coin numbers that fly to the counter ·
trash avalanches with dust · vacuum swirl and glow rings that change colour with upgrades · gold sparkle and
spatial chime · crate light beams by rarity · reader cracking animation with a drumroll · screen shake on big
burns · the cat · a camera move for every big unlock · the ending: violet flash, coins raining, stats counting.

## Pain points from the reference playthrough, and our fixes

| Problem | Our answer |
|---|---|
| Unclear win condition | Goal card from minute one, seed-phrase progress, tracker at the end |
| Stuck in holes | Max slope, pit lift, grapple, *I'm stuck* button |
| Too dark deep down | Work lights, glowing debris, stronger lamp |
| Burned important items | Keepsakes (sticks, parts, trophies, shelter parts) are spat back from the start |
| Crate loot worthless late | Loot scales with income |
| Splitter vs sorter confusion | Different shapes and colours, I/O arrows, "expects X" warnings |
| "Fix the faults" with no pointer | Fault list with click-to-locate |
| Useful QoL found too late | Shop nodes advertise themselves via tips when relevant |
| Cubes from miners by hand | Drones collect cubes |
| Late game buries the deck in crates | Black holes and miners crack crates open; loot goes to the tray |
| More sticks than anyone can read | The tray holds 40; VAL reads them for you |
