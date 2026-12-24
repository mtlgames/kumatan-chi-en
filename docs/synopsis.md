# Synopsis

A life simulation in real time over 14 days, not a branching story. The player is the new keeper (named by the player, `%1`,
sex unknown: never he or she) at the Nigiwai Zoo and looks after Kumatan, a small bear girl who boards there while her
own, the Onboro Zoo, is renovated. All animals look like people with ears and tails. Kumatan learns tricks, performs them
in the Kumatan Show, earns money and popularity; the player buys food, furniture and toys from Sumomo's shop.

Each friend has a series of short scenes. The letter in a file name is the state Kumatan is in: `a` first meetings; `b` to `d`
she is neglected, listless or sulking; `e` to `j` everyday scenes from bad to good mood; `k` to `m` she is popular and happy, `n` a
thank-you or a last secret. (A guess from the texts: read the scene itself.)

Running threads:
- Rabitan (らびたん) acts the rich lady but lives like the rest; she prays to an idol, wants to be a star, and sees Kumatan first as
  a rival, later as her best friend.
- Neko-kun (ねこくん) is a stray who treats the zoo as his turf, brings Kumatan food and calls her クマ公. He mistakes her for a raccoon dog.
- Tora (とらのおねえさん) slips out of her cage to visit. She claims a hundred conquests and has never had a boyfriend.
- Ushi (うしのおねえさん) says she comes from Planet Moo-Moo and looks for her prince; she sells milk and recruits for a holy Nyu-Nyu.
  Now and then her real, rough self slips out and she denies it.
- Sarujii (さるじぃ) peeps at Ushi and Sumomo, steals underwear and towels (the "missing towel" scenes run across several characters)
  and tells war stories.
- Maguro (まぐろう) sends video letters. He is in love with Sumomo and comes in secret to the shows: among the audience he is the one with うはっ.
- The director (園長) opens and closes the story. In the good ending Maguro lets Kumatan stay at the Nigiwai Zoo; in others she goes home and
  comes back because the cheap renovation fell apart, or the keeper is scolded and gets more time.

Story-pass chapters, with the files in order:

## Prologue and epilogue
scripts: events/eve_prol_*.json events/eve_epil_*.json
## Rabitan
scripts: events/eve_rabi_*.json
## Neko-kun
scripts: events/eve_neko_*.json
## Big Sis Tora
scripts: events/eve_tora_*.json
## Big Sis Ushi
scripts: events/eve_ushi_*.json
## Sarujii
scripts: events/eve_saru_*.json
## Maguro
scripts: events/eve_magu_*.json
## Hot spring
scripts: events/eve_furo_*.json
## Sumomo's shop
scripts: events/eve_sumo_*.json arm9/shop.json arm9/items.json
## Practice and shows
scripts: arm9/tricks.json arm9/lessons.json arm9/show.json
## Thoughts
scripts: arm9/thoughts.json
## Menus and credits
scripts: banner.json arm9/system.json arm9/extras.json arm9/furniture.json arm9/ticker.json arm9/credits.json
