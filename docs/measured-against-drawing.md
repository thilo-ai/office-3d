# The tape measure against the drawing

This file is written by `python3 -m office.floor_plan` from `office/sizes.py`. Change the sizes there, not here.

All sizes are in centimetres. The first plan is the design drawing. **Drawn** means that the number was not printed on it and was read from its lines, so it can be 1 off. A size measured with a tape wins.

![Floor plan with the differences in colour](floor-plan.svg)

## Measured, and different from a printed size

| Room | Size | First plan | Now | Difference |
|---|---|---|---|---|
| Small office | Length | 480 | 478 | −2 |
| Small office | Depth | 215 | 208 | −7 |
| Small office | Terrace wall to the room door | 337 | 317 | −20 |
| Big office | Depth | 398 | 388 | −10 |
| Big office | Terrace wall to the short wall | 484 | 482 | −2 |
| Office for three | Length | 450 | 445 | −5 |
| Office for three | Depth | 297 | 285 | −12 |
| Meeting room | Length | 450 | 443 | −7 |
| Meeting room | Depth | 316 | 308 | −8 |

## Measured, and different from the lines of the drawing

| Room | Size | First plan | Now | Difference |
|---|---|---|---|---|
| Small office | Terrace door | 155 (drawn) | 153 | −2 |
| Small office | Terrace wall, south of the door | 10 (drawn) | 5 | −5 |
| Small office | Room door with its frame | 90 (drawn) | 102 | +12 |
| Small office | Room door to the east wall | 65 (drawn) | 59 | −6 |
| Big office | Sliding terrace door | 280 (drawn) | 275 | −5 |
| Big office | Terrace wall, south of the door | 60 (drawn) | 55 | −5 |
| Big office | Small office door to the end of the wall | 209 (drawn) | 205 | −4 |
| Big office | Short wall, thickness | 12 (drawn) | 14 | +2 |
| Big office | Short wall, length | 63 (drawn) | 58 | −5 |
| Big office | Vent block, width | 67 (drawn) | 69 | +2 |
| Big office | Vent block, depth | 34 (drawn) | 35 | +1 |
| Big office | Kitchen wall, free length | 282 (drawn) | 280 | −2 |
| Office for three | Window wall, north of the window | 45 (drawn) | 43 | −2 |
| Office for three | Window wall, south of the window | 69 (drawn) | 60 | −9 |
| Office for three | North wall to the door | 197 (drawn) | 183 | −14 |
| Office for three | Door with its frame | 90 (drawn) | 103 | +13 |
| Meeting room | Window wall, north of the window | 44 (drawn) | 56 | +12 |
| Meeting room | Window wall, south of the window | 90 (drawn) | 69 | −21 |
| Meeting room | Passage beside the TV wall | 110 (drawn) | 108 | −2 |
| Meeting room | TV wall | 206 (drawn) | 198 | −8 |

## Measured, and the same

| Room | Size | First plan | Now | Difference |
|---|---|---|---|---|
| Small office | Terrace wall, north of the door | 50 (drawn) | 50 | same |
| Big office | Terrace wall, north of the door | 58 (drawn) | 58 | same |
| Office for three | Window | 183 (drawn) | 183 | same |
| Meeting room | Window | 182 (drawn) | 182 | same |

The ceiling is 261 on both plans. The clear width of the small office door is 82 on both.

## Not measured, but changed

These follow from measured sizes, from the printed number, or from what is left between two measured rooms.

| Room | Size | First plan | Now | Difference |
|---|---|---|---|---|
| Big office | Niche, short wall to vent block | 244 (drawn) | 246 | +2 |
| Big office | Kitchen wall, north of the free length | 82 (drawn) | 73 | −9 |
| Bathroom 1 | Depth | 175 (drawn) | 165 | −10 |
| Bathroom 2 | Depth | 194 (drawn) | 186 | −8 |
| WC | Depth | 181 (drawn) | 174 | −7 |
| Walls | Between office for three and meeting room | 12 (drawn) | 15 | +3 |
| Walls | Between bathroom 1 and hallway | 12 (drawn) | 10 | −2 |
| Walls | East wall of the WC | 12 (drawn) | 14 | +2 |
| Walls | Between bathroom 2 and meeting room | 12 (drawn) | 14 | +2 |
| Walls | Wall end beside the hallway, thickness | 12 (drawn) | 8 | −4 |

- The inside of the flat was 625 deep on the first plan. By the tape it is 208 + 388 and a wall of 12, so 608. That is 17 less.
- Through the other two rooms it is 285 + 308 and a wall of 12, so 605. The measured plan calls the wall thickness approximate, so the wall between these two rooms is drawn 15 thick. All four measured depths are kept that way.
- The rooms in the middle were not measured. With their old depths they need 625 and only 608 is there. Bathroom 2 follows from the TV wall: 198 less a wall of 12 is 186. Bathroom 1 is mark B below.

## Not measured, kept from the first plan

| Room | Size | Value | Source |
|---|---|---|---|
| Big office | Length | 811 | design, printed |
| Big office | Opening to the hallway | 124 | design, drawn |
| Big office | Wall end beside the hallway | 63 | design, drawn |
| Bathroom 1 | Length | 285 | design, printed |
| Bathroom 2 | Length | 285 | design, printed |
| Hallway | Narrow part, width | 110 | design, printed |
| WC | Width | 120 | design, printed |
| Storage | Width | 130 | design, drawn |
| Storage | Depth | 71 | design, drawn |
| Terrace | Length | 590 | design, printed |
| Terrace | Depth | 140 | design, drawn |
| Hallway | Entrance door | 100 | design, drawn |
| Walls | Inner walls, usual thickness | 12 | design, drawn |

The measured plan still prints 174 for bathroom 2 and 152 for the terrace, in brackets. We do not use them: 174 does not fit the measured TV wall, and for the terrace the drawn 140 was decided before.

## Areas in m²

| Room | First plan | Measured plan |
|---|---|---|
| Small office | 10.3 | 9.9 |
| Big office with the kitchen | not given | 31.2 |
| Office for three | 13.4 | 12.7 |
| Meeting room | 14.2 | 13.6 |

## New on the measured plan

| Height | Measured plan | Our estimate from the photos |
|---|---|---|
| Window sill, office for three | 61 | 57 |
| Window sill, meeting room | 61 | none |
| Window height, office for three and meeting room | 186, so the top is at 247 | top at 244 |
| Double terrace door, small office | about 245 | 244 |
| Sliding terrace door, big office | about 240 | 244 |
| Radiator, meeting room | 55 | none |
| Water connections, kitchen wall | 55 | none |

- Water connections on the kitchen wall at 155, 169.5 and 181, counted from the north end of the free length.
- Tiles in front of the kitchen wall, about 80 deep.
- The outlet for the hood is on the vent block, near the ceiling.
- Places of the lamps, radiators and indoor air conditioners are drawn, without numbers.

## What does not add up

The letters are the yellow marks on the plan.

- **A.** Small office: the diagonal is 514, but 478 × 208 would give 521. Drawn as a rectangle. Measure both diagonals again.
- **B.** Bathroom 1: 165 deep here. Before, we chose the drawn 175, but then only 98 stays for the hallway. 165 is printed on both plans, and with it the bathtub fits against the wall as in the photo.
- **C.** Meeting room door: its own sheet shows it beside the TV wall, the whole plan in the hallway wall. Drawn in the hallway wall, as in the photo.
- **D.** Wall end by the kitchen: the tape puts its south side 4 to 7 further north than the meeting room wall. On the first plan both are in one line. Measure the 73 beside it.

Small ones, not marked:

- Office for three: both side walls add up to 286, the room is 285.
- Meeting room: the window wall adds up to 307 and the west wall to 306, the room is 308. The passage is drawn 110 wide, 2 more than measured.
- Office for three is 445 long and the meeting room 443. The wall beside the TV is drawn 14 thick to take up the 2.
- On the first plan two printed numbers do not match its own lines: 337 to the small office door is drawn 325, and 484 to the short wall is drawn 488. The pale red walls on our plan follow the lines.
- The whole-plan sheet of the measured plan still has the old lines with new numbers. Our plan is drawn new from the numbers.

## What it means for the furniture

- **Kitchen:** 276 on a free wall of 280, so 4 stays open, not 6. All three water connections are behind the unit with the sink, which stands from 130 to 190.
- **Fridge-freezer:** about 67 deep beside a short wall that is now 58, so it sticks out about 9, not 4.
- **TV:** 145 on a wall of 198. It fits.
