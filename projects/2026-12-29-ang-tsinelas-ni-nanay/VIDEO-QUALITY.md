# The video quality of "Ang Tsinelas ni Nanay"

This is the bar for the next stories: what the user approved on 29 December 2026, in numbers. They were read from the 49 saved Blender files, from the scripts and from the finished MP4. How the story itself was made is in `HOW-IT-WAS-MADE.md`.

Take these values as the start for a new film and judge every new set by eye: other places need another light and another grade. Do not go below this quality without telling the user first.

## 1. What the user asked for, and how the film does it

On 28 and 29 December the user named what every story clip should have.

| Asked for | In this film |
|---|---|
| Procedural geometry | People, trees, house, street and letters are built by Python scripts. No downloaded model. 0.86 to 1.85 million faces are in the picture, counted with all copies. |
| Noise displacement | The yard, the road and the leaf masses get their bumps from Perlin noise in the geometry itself (`fbm` and `perlin` in `kit.py`), the finer ones from bump maps in the materials. |
| Instanced foliage | Grass, leaves and palm fronds are thousands of copies of a few small shapes (Geometry Nodes), each turned, sized and tinted a little differently. |
| PBR materials | 91 to 188 materials a shot, all on the Principled shader. Colour, roughness and bumps come from noise. There is no picture file on any surface. |
| Atmospheric scattering | The yard's sky is Blender's multiple-scattering sky. The haze in front of it is a real volume, so far things turn paler and the sun shows in the air. |
| Volumetric clouds | Real volumes, 300 m up and 620 m thick, in the 12 shots that show the sky by day. |
| Particles | Rain (2,600 threads and 900 splashes), falling leaves, sparks, dust and foam. They are copies moved by formulas. Blender has no particle simulation that runs on the graphics card; the card only draws them. Say so if the user asks. |
| Motion blur | In every frame, half a frame long. |
| Shadow mapping | EEVEE's shadow maps with a pool of 1,024 MB and two rays a light. |
| Water | The road has a wetness from 0 to 1. Puddles have ripples, rings of rain and reflections of the lamps. |
| Volumetric and emissive light | Shafts of sun in the haze, halos round the street lamps, bulbs and sparks that really shine. |
| Bloom and colour grade | In every shot, a little different for each light (section 4). |

## 2. The picture

| | |
|---|---|
| Size | 1080 x 1920 (9:16), rendered at full size, never scaled up |
| Frames | 30 a second, 4,006 frames, 133.5 seconds |
| Frame files | PNG, 8 bits a colour, about 2.5 MB each |
| Engine | EEVEE of Blender 5.3 |
| Samples | 16 a pixel; 48 in S29 and S34c, where the whole picture is out of focus and 16 show grain |
| Motion blur | On, shutter 0.5, centred on the frame |
| Ray tracing (reflections) | On: screen tracing, full resolution, roughness up to 0.5, quality 0.6, thickness 0.1, with denoising. Fast GI is off, three diffuse bounces. |
| Shadows | Pool 1,024 MB, 2 rays, 6 steps, light threshold 0.01 |
| Air (volumes) | Tiles of 4 pixels, 96 steps, from 0.1 to 4,200 m in the yard and to 60 m in the street. No volume shadows. |
| Colour | View transform Khronos PBR Neutral, no look, exposure -0.1, gamma 1 |
| Depth of field | In every shot, always focused on the thing the line is about |

These are set in `ilaw.engine`, `look.quality` and `render_shot.py`. Two values are easy to lose: a shadow pool that is too small drops shadows without a word, and air tiles that are too big show as blocks in the haze (4 pixels at full size, 2 for tests at half size and below).

## 3. The light

A person must be readable first; the mood comes second.

**The yard** has one sun and the sky. The sun's place is given as the angle on the ground and its height, the strengths of sun and sky in Blender's units:

| Time | Angle, height | Sun | Its colour | Sky |
|---|---|---|---|---|
| Morning | -52, 43 degrees | 3.9 | 1, .93, .80 | .115 |
| Noon | -60, 62 | 4.3 | 1, .97, .90 | .105 |
| Late afternoon | -46, 27 | 3.9 | 1, .82, .60 | .15 |
| Dusk | -30, 13 | 3.5 | 1, .68, .40 | .20 |
| Before sunrise | 62, 3 | 0.7 | 1, .70, .52 | .42 |
| Sunrise | -34, 12 (S35 and S35b: -62, 12) | 3.4 | 1, .76, .50 | .22 |

The lower the sun, the more the sky has to give, or the shadows turn black. The aerosol density is 1.1. The sun is 1.2 degrees wide, so shadows are sharp near the thing and soft far away. In S15 the sun runs through two and a half days in 3.5 seconds.

**The street** has three lights, and one shot without:

- *Rain:* warm street lamps of 2,600 watts (1, .74, .44), a blue light from behind that draws the edge of each body and each raindrop, wet ground. In S12 and S23b the lamps go out one after the other.
- *Fiesta:* 18 to 20 lamps, bulbs of 150 watts and street lamps of 1,500 watts, a dark sky in three colours, stars, and the moon in one shot.
- *Sunrise:* a low sun (angle -96, height 7, strength 3.6, colour 1, .70, .44, sky .24), long shadows, warm haze.
- *The dark* (S13): only the sky and one small lamp. The picture is dark on purpose, and the faces can still be read.

**Faces.** Broken sunlight through leaves draws hard patches on a face. In S08, S09, S22, S29b, S31 and S32 the person has a sun of their own without shadows (`araw_sa_tao`, only for that person: 45 % of the real sun at noon, 55 to 90 % in the street).

## 4. The grade

The same order in every shot (`look.grade`): exposure, bloom (threshold 0.85, smoothness 0.35, size 0.7), lift and gain, contrast, a soft shoulder for the highlights (1.8), saturation, vignette. No film grain.

| Light | Saturation | Contrast | Bloom | Vignette | Gain (red, green, blue) |
|---|---|---|---|---|---|
| Yard by day | 1.06 | 3 | .12 | .12 | 1.01, 1, .985 |
| Rain | 1.10 | 4 | .22 (S13 .30) | .20 (S13 .05) | 1.02, 1, .985; lift .985, .995, 1.02 |
| Fiesta | 1.00 | 4 | .22 to .26 | .16 to .24 | as in the rain |
| Street at sunrise | 1.04 | 3 | .16 to .24 | .14 | 1.05, 1, .95; S29b, S30 and S31 brighter: 1.2, 1.14, 1.07 |
| Yard before sunrise | 1.06 | 3 | .12 | .12 | S33 1.16, 1.11, 1.04; S33b 1.10, 1.06, 1 |

Contrast here is Blender's own number, not per cent. Neighbouring shots of the same place must match; put their stills side by side.

## 5. People, skin, cloth

- **Skin:** roughness .50 to .60, a little light under the surface (subsurface .16), specular .42, very fine bumps. Cheeks can turn red.
- **Eyes:** glass beads with real lids and a highlight from the lamps. Under a bright sky they mirror it and turn grey, so the shine goes down there.
- **Hair:** thick combed locks, darker at the root, roughness .34 to .50 with a thin coat of .12.
- **Cloth:** roughness .86, threads and soft folds as a bump, a soft sheen of .25. Skirts have real folds.
- **Faces are kept within 50 degrees of the camera.** Beyond that a blocky face cannot be read.
- Nobody stands still: breath, sway, blinks and small jumps of the eyes run in every shot, and the lips follow the voice.

## 6. The camera

- Lenses from 24 to 60 mm, mostly 30 to 40. Openings from f/1.3 (a blurred look through tears) to f/18, mostly f/4 to f/8.
- One movement a shot, slow and with a reason. The last frame of a movement never stops with a jerk.
- Low: between 0.13 and 1.7 metres high in nearly every shot.
- The subject fills the middle and upper part. y 1230 to 1400 stays free for the subtitle, y 265 and lower for big words.

## 7. Words and subtitles

- Subtitles: Inter ExtraBold 62 px, white with a dark edge of 7 px, line distance 77 px, last line at y 1365, between x 140 and 940, at most two lines. Each stands at least 1.1 seconds, starts two frames before its first word and pops in over three frames.
- Key words: yellow `#FFC414`, red `#FF5A3A`, cyan `#8FF3FF`.
- Words in the scene are 3D letters that take the scene's light, three words at most.

## 8. Sound

| | |
|---|---|
| Loudness of the film | -14.0 LUFS (target -14), loudness range 3.4 LU |
| Highest peak | -2.1 dBTP on the finished MP4 (limit -1) |
| Voice above everything else | At least 8.2 dB in the band of speech and 10.3 dB overall; in the middle 12.4 and 13.7 dB |
| Voice before mixing | -16 LUFS |
| Music, background, effects before ducking | -21, -28 and -23 LUFS |
| Ducking under each word | Music 14 dB, background 18 dB, effects 12.5 dB below the voice; starts 0.14 seconds before the word and comes back over half a second |
| Last step | One gain for the whole film, then a limiter working at 192 kHz (attack 3 ms, release 70 ms) |
| Silences | Three, down to -140, -69 and -44 dBFS |

## 9. The MP4

| | |
|---|---|
| Video | H.264 High, level 4.0, yuv420p, bt709 (limited range), 8.6 Mbit/s |
| Sound | AAC-LC, 48 kHz stereo, 191 kbit/s |
| Size | 147 MB for 2:13.5 |
| Made by | Blender's own video editor, constant quality HIGH, preset GOOD, with the index at the start of the file, so that it plays at once |
| Single clips | H.264, `libx264` medium, CRF 14, without subtitles and sound |

Facebook compresses the film again after the upload. Send it this file, never a smaller copy, and never one that went through a chat app.

## 10. All 49 shots

Lens, opening (f) and distance to the sharp point are given at the start and at the end of a movement. "Lamps" counts every light, the sun too. "Million faces" counts the copies.

| Shot | Starts | Seconds | What it shows (its clip's name) | Light | Lens, mm | f | Focus, m | Lamps | Million faces | People |
|---|---|---|---|---|---|---|---|---|---|---|
| S01 | 0:00.0 | 3.4 | tsinelas sa hangin | morning, clouds | 27 | 8 | 2.2 to 4.6 | 1 | 1.81 | 2 |
| S02 | 0:03.4 | 4.9 | isandaang guhit | morning | 24 to 27 | 5.6 | 0.6 to 0.8 | 1 | 1.65 | 1 |
| S03 | 0:08.3 | 3.1 | ako si buboy | morning, clouds | 40 to 30 | 4 | 0.7 to 1.3 | 2 | 1.62 | 1 |
| S04 | 0:11.4 | 3.8 | batas naming mga bata | morning, clouds | 35 | 8 | 3.1 | 1 | 1.74 | 3 |
| S05 | 0:15.2 | 2.4 | puno ng aratiles | morning, clouds, sun patch on him | 38 | 4 | 2.4 to 2.1 | 3 | 1.64 | 1 |
| S06 | 0:17.6 | 1.9 | buboy lumingon ka | morning, clouds | 34 | 4.5 | 3.1 to 0.8 | 1 | 1.69 | 1 |
| S07 | 0:19.5 | 4.1 | sablay | morning, clouds, sun patch, falling leaves | 39 | 4.5 | 2.6 | 3 | 1.64 | 1 |
| S08 | 0:23.5 | 4.7 | sa duyan | noon, clouds, own sun for him | 35 | 7.1 | 3.2 to 1.9 | 3 | 1.76 | 2 |
| S09 | 0:28.2 | 4.3 | dumaan sa ilong ko | noon, clouds, own sun for him | 60 to 42 | 5.6 to 9 | 1.9 to 2.1 | 3 | 1.64 | 1 |
| S10 | 0:32.5 | 2.5 | ligo sa ulan | rain, lamps on | 30 to 31 | 3.5 | 3.9 to 2.9 | 9 | 0.94 | 1 |
| S11 | 0:35.0 | 1.9 | sigaw sa ulan | rain, blue light twice | 34 | 4.5 | 3.1 to 0.8 | 7 | 0.97 | 1 |
| S12 | 0:36.8 | 3.4 | namatay ang ilaw | rain, lamps go out one by one | 28 to 27 | 5.6 | 3.0 to 5.2 | 11 | 0.94 | 1 |
| S13 | 0:40.2 | 3.0 | brownout | no light but the sky and one small lamp | 38 | 6.3 | 1.9 | 1 | 0.99 | 3 |
| S14 | 0:43.2 | 4.1 | nanay zero | late afternoon, clouds, thrown leaves | 35 to 24 | 8 | 1.5 to 4.5 | 1 | 1.85 | 4 |
| S15 | 0:47.3 | 3.5 | lumaki ako | morning to night to morning, twice | 38.5 | 5.6 | 1.6 | 2 | 1.56 | 0 |
| S16 | 0:50.8 | 3.8 | sampung hagis | fiesta | 28 | 16 | 0.9 to 2.5 | 19 | 1.31 | 7 |
| S16b | 0:54.5 | 1.6 | mabait na aso | fiesta | 47 | 3.2 | 1.4 to 1.2 | 18 | 1.05 | 3 |
| S17 | 0:56.1 | 3.5 | tabi anak | fiesta | 40 | 16 | 1.9 to 1.6 | 19 | 1.35 | 8 |
| S18 | 0:59.6 | 3.9 | lipad ang lata | fiesta, moon | 24 to 50 | 11 | 0.8 to 4.9 | 19 | 1.31 | 7 |
| S19 | 1:03.5 | 4.5 | asintado ka pala | fiesta | 33.5 | 8 | 2.4 to 2.2 | 19 | 1.26 | 7 |
| S20 | 1:08.0 | 3.2 | sinong may sabi | fiesta | 41 | 3.2 | 1.1 to 0.9 | 19 | 0.87 | 1 |
| S20b | 1:11.2 | 2.1 | sa mata ni buboy | fiesta, then inside his eye | 36 | 3.2 to 18 | 1.0 to 0.1 | 19 | 0.89 | 1 |
| S21 | 1:13.3 | 2.1 | may ahas | morning, sun patch | 32 | 7.1 | 1.4 to 1.2 | 4 | 1.76 | 2 |
| S22 | 1:15.5 | 2.7 | nahuhulog na niyog | noon, own sun for him | 24 | 16 | 5.1 to 1.3 | 3 | 1.63 | 1 |
| S23 | 1:18.2 | 2.4 | putol na kable | rain, sparks | 31 to 37 | 6.3 | 1.6 to 3.2 | 9 | 1.07 | 2 |
| S23b | 1:20.6 | 2.2 | pinatay ang ilaw | rain, sparks, lamps go out | 30 | 6.3 | 2.5 to 2.2 | 14 | 0.95 | 1 |
| S24 | 1:22.8 | 1.3 | isandaang hagis | late afternoon | 25 | 8 | 1.1 | 1 | 1.56 | 0 |
| S24b | 1:24.1 | 0.6 | gansa | morning | 30 | 9 | 1.9 | 1 | 1.63 | 1 |
| S24c | 1:24.7 | 0.5 | paso | morning | 30 | 9 | 2.0 | 1 | 1.63 | 1 |
| S24d | 1:25.2 | 0.6 | bisikleta | morning | 27 | 9 | 2.4 | 1 | 1.63 | 1 |
| S24e | 1:25.8 | 2.0 | isandaang tama | late afternoon | 24 | 8 | 2.6 to 1.9 | 1 | 1.56 | 0 |
| S25 | 1:27.8 | 2.1 | bakit hindi mo sinabi | fiesta | 41 | 2.4 | 1.4 to 1.3 | 19 | 0.89 | 1 |
| S26 | 1:29.9 | 3.6 | lagi kong sinasabi | fiesta | 41 | 3.5 | 1.8 to 1.6 | 20 | 0.94 | 2 |
| S27 | 1:33.5 | 3.6 | takot pala | morning, clouds | 34 to 31 | 5.6 | 3.1 to 2.9 | 1 | 1.69 | 1 |
| S28 | 1:37.2 | 4.4 | hindi ako lumingon | dusk, clouds | 38 | 6.3 | 4.4 to 3.2 | 2 | 1.75 | 2 |
| S29 | 1:41.6 | 2.4 | malabo na ang mata | street at sunrise, seen out of focus | 35 | 3 | 0.3 | 1 | 0.88 | 1 |
| S29b | 1:44.0 | 1.8 | paalis na si buboy | street at sunrise, own sun for both | 36 | 11 | 3.9 to 4.1 | 4 | 0.94 | 2 |
| S30 | 1:45.8 | 2.0 | lumingon ka ulit | street at sunrise | 35 | 5 | 2.8 to 1.2 | 2 | 0.87 | 1 |
| S31 | 1:47.8 | 2.7 | sapul ako | street at sunrise, own sun for both | 27 | 8 | 1.6 to 2.1 | 3 | 0.94 | 2 |
| S32 | 1:50.5 | 1.9 | lumingon ako | street at sunrise, own sun for him | 36 | 3.5 | 1.2 to 1.0 | 3 | 0.88 | 1 |
| S33 | 1:52.4 | 1.4 | walang ahas | yard before sunrise | 36 | 6.3 | 2.6 to 2.3 | 2 | 1.56 | 0 |
| S33b | 1:53.7 | 1.2 | walang niyog | yard before sunrise | 33 | 8 | 3.5 to 3.2 | 2 | 1.57 | 0 |
| S33c | 1:54.9 | 1.5 | si nanay lang | street at sunrise | 46 | 5.6 | 4.1 to 3.6 | 2 | 0.86 | 1 |
| S34 | 1:56.4 | 2.2 | patingin ng mukha mo | street at sunrise | 42 | 3.5 | 1.4 to 1.2 | 2 | 0.86 | 1 |
| S34b | 1:58.7 | 1.7 | tsinelas sa paa | street at sunrise | 40 | 5.6 | 0.8 | 2 | 0.94 | 2 |
| S34c | 2:00.4 | 1.8 | mukha ng anak | street at sunrise, out of focus, then sharp | 26 | 1.3 | 0.4 to 0.7 | 2 | 0.91 | 2 |
| S35 | 2:02.2 | 2.8 | nanay isandaan | yard at sunrise | 29 | 8 | 1.5 to 1.8 | 2 | 1.62 | 1 |
| S35b | 2:04.9 | 2.5 | isandaan at isa | yard at sunrise | 46 | 4.5 | 2.9 to 2.8 | 2 | 1.68 | 2 |
| S36 | 2:07.4 | 6.1 | tanong | yard at sunrise, clouds | 33.5 | 8 | 2.7 to 2.5 | 2 | 1.77 | 2 |

## 11. How to check that a film reaches this level

1. **Numbers:** run the checks of `HOW-IT-WAS-MADE.md`, section 14, on the frames and on the MP4. These must hold:

   | Check | Limit |
   |---|---|
   | Frames | None missing, none black or empty except on purpose |
   | Smeared frames, jumps of light, jerks after a cut | None, or each one looked at and explained |
   | Loudness, true peak | -14 LUFS (0.3 either way), below -1 dBTP |
   | Voice above the rest | 8 dB or more under every subtitle |
   | Effects | Within one frame of their picture |
   | Subtitles | Read back equal to the script, at least 1.1 seconds each, none across a cut |
   | Faces | Within 50 degrees of the camera where they speak or feel something |

2. **Eyes:** look at every shot in rows of 8 to 12 full-size frames, and once more at 270 pixels wide, as a phone shows it.
3. **Side by side:** put a still of the new film next to a still of this one (`storyboard.pdf`, or the pictures in `setup/test/mac/`). Faces as clear? Colours as rich? Shadows as soft? Is there haze, depth and one clear thing to look at? If the new one looks poorer, mend it before the user sees it.

**On the Windows PC, before the first new film:** render the four reference frames there and compare them with the Mac's (`INSTALL.cmd test`). The Mac draws through Metal, the PC through Vulkan or OpenGL, so single pixels may differ. Colour, shadows, haze and reflections must look the same.

## 12. How long it takes

On the Mac mini M4 Pro: 1.3 to 2 seconds a full-size frame when one process runs alone, about 4 seconds in each process when two to four share the graphics card. S29 needs 9 to 11 seconds and S34c 8 seconds because of their 48 samples. All final frames together took about 16,200 seconds of process time. The PC will have its own numbers: measure ten frames before telling the user a time.

## 13. What lowers the quality

- Rendering at half size and scaling up; fewer than 16 samples; no motion blur "to save time".
- One light for everything. Each scene needs a key light, light from the sky and something bright behind the person.
- Flat colours without noise, bumps or different roughness: the picture looks like plastic.
- Things that stand in one plane (they flicker), props that float, feet that slide.
- A new model of a person made in a hurry. The faces decided whether the user liked a film. Improve `laruan.py`; do not go round it.
- Encoding twice. Cut from the PNG frames or from the CRF 14 clips, never from a finished MP4.
- Repairing in the edit what is wrong in the picture. Render the shot again.
