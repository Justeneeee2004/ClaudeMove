"""Ang Tsinelas ni Nanay: the story in one place. Every other file (narration.txt, the voice text, STORY.md, the script page) is written from
here by page/make_page.py, so a correction is made once. Plain data, no imports.

Fiction, made for this film. The narrator is the son, a grown man who looks back.
"""

TITLE = "Ang Tsinelas ni Nanay"
STYLE = "Fiction, written for this film"
PLACE = "A small house with a yard, an aratiles tree, a hammock between two coconut palms, a wall full of chalk marks, and the street in front of the gate"
STATUS = "script, people and voice approved on 29 December 2026: hook A, closing question A, the first option of every story choice, no corrections. The film was approved the same day"
DATES = "No year is said. He is eight in the first half, a grown man at the fiesta and today"
SUMMARY = [
    "A hundred times Nanay has thrown her red slipper at Buboy, the naughtiest boy in the barangay, and a hundred times she has missed. The children keep the score in chalk on the wall: Nanay zero, Buboy a hundred. They have one law: when the slipper flies, run, and never look back.",
    "Years later, at the fiesta, Buboy plays tumbang preso and misses ten times out of ten. “Tabi, anak,” says Nanay. She takes off her old slipper, throws it once from the other end of the street, and the can flies.",
    "So why did she always miss him? “Anak, sino'ng may sabing ikaw ang inaasinta ko?” Who said that she was aiming at him? Now we see the same three throws from behind: a snake in the tree, a falling coconut over the hammock, a broken cable in the water. A hundred throws, a hundred hits.",
    "And every single time she had told him. “Lumingon ka!” was never a scolding. It was a warning, and he never once looked back.",
    "Today Nanay's eyes are weak, and he is leaving to work abroad. “Buboy! Lumingon ka!” For the first time the slipper hits him, and he turns round. No snake, no coconut. Only Nanay, who wants to see his face once more.",
]

# (where, what)
CLUES = [
    ([4], "The children's law: never look back. That is the whole reason why he never finds out."),
    ([6, 8, 11], "Nanay always shouts the same words, “Lumingon ka!”, and her eyes never rest on him. They look past him. Everybody hears a scolding, but it is a warning, word for word."),
    ([5, 7], "Something thin and green slides through the leaves behind Buboy. After the throw it is gone."),
    ([8, 9], "A small round shadow grows on his belly in the hammock. Then a TOK outside the picture, and a coconut rolls through the background. Nobody looks at it."),
    ([10, 11], "Behind the dancing boy a cable hangs from the post. A blue flash lights Nanay's face. It looks like lightning, but no thunder follows."),
    ([14], "While the children celebrate, Nanay walks through the background barefoot, picks up her slipper and holds a hand to her heart."),
]

# (words, first picture, why)
HOOKS = [
    ("Bakit laging sablay ang tsinelas ni Nanay?",
     "Time stands still: a huge red slipper turns in the air past the ear of a running boy, and Nanay still stands on one leg from the throw.",
     "Recommended. Everybody knows that a mother's slipper never misses, so the question itself is strange. It stays open for more than a minute, and the twist answers it word for word."),
    ("Isandaang beses akong binato ng tsinelas. Sablay lahat.",
     "The camera races along a wall full of chalk marks.",
     "A number and a joke. Faster to understand, but it tells and does not ask. I would shorten line 2 for it."),
    ("'Pag lumipad ang tsinelas ni Nanay, huwag kang lilingon.",
     "Three children stand frozen at the fence while the shadow of a slipper passes over them.",
     "It sounds like a ghost story and puts the key word first. A little mysterious, but the question why she always misses comes later."),
]
QUESTIONS = [
    ("Ikaw, anong sigaw ng nanay mo ang naririnig mo pa rin?",
     "Recommended. Everybody has a line of their own to type, funny or sad, and people who have lost their mother can answer it too."),
    ("Ikaw, kailan mo huling nilingon ang nanay mo?",
     "The most emotional one. It repeats the key word, but it can feel like a reproach, so more people may stay silent."),
    ("Tsinelas, hanger, o walis: ano ang sa nanay mo?",
     "Easy and funny, one word is enough. But it turns the film back into a joke about hitting children, right after we said that she never did. It would work better as your own first comment under the post."),
]

# (question, [(choice, why)]): the first choice is the one the script uses
CHOICES = [
    ("How does the story end?", [
        ("The last slipper hits him, he looks back, and she only wants to see his face again. Recommended.",
         "Nobody dies. People cry because he turns round in time, and it is the first throw that was really meant for him."),
        ("Nanay is gone. He hears “Lumingon ka” one last time, turns round, and the gate is empty.",
         "Much sadder. I would rewrite lines 29 to 35."),
    ]),
    ("How do we find out that she never misses?", [
        ("One throw at tumbang preso. Recommended.",
         "The street game is played with exactly these two things, a slipper and a tin can, and nearly everybody has played it. It also uses the same street as the rain, now full of lights."),
        ("One throw at the stack of cans at the perya.",
         "More lights and a ferris wheel, but one more place to build, and no reason why it should be a slipper."),
    ]),
    ("Where does he go?", [
        ("Abroad. Recommended.", "Every family with somebody abroad knows this goodbye."),
        ("To Manila.", "Softer. But he could be home again next weekend, so the last look weighs less."),
    ]),
    ("Title", [
        ("Ang Tsinelas ni Nanay", "Everybody knows at once what it is about, and nobody expects the ending."),
        ("Sablay!", "Short and loud. Good on a cover."),
        ("Lumingon Ka", "The sentence the whole film turns on. More serious, and nobody knows yet what it means."),
    ]),
]

PARTS = [
    ("Hook", "One frozen moment and a question that sounds wrong"),
    ("Context", "The naughtiest boy, a hundred throws, and one law"),
    ("The first throw", "The aratiles tree"),
    ("The second throw", "The hammock"),
    ("The third throw", "The rain"),
    ("The score", "Nanay zero, Buboy a hundred. Then the years go by"),
    ("Turning point", "One throw at tumbang preso"),
    ("The twist", "The same three throws, seen from behind"),
    ("What she was shouting", "Two words, heard for the first time"),
    ("Today", "The first throw that is meant for him"),
    ("Closing question", "One question, held long enough to read"),
]

# One row is one line of the script and one shot. part: index in PARTS. side: where we are (yard; wall: the chalk score; street; truth: a place we
# know, now seen from behind; today). tag: a delivery tag for the voice where the mood changes. hold: seconds of silence added after the line.
# cam: a picture that comes back later.
LINES = [
    dict(part=0, side="yard", when="A bright morning", place="The yard", cam="The throw", tag="[Filipino accent] [warm] [curious]",
         text="Bakit laging sablay ang tsinelas ni Nanay?",
         seen="Time stands still. A red slipper, huge in front of us, turns slowly in the air just past a boy's ear. He runs straight at us, arms up, one tooth missing, eyes on the slipper. Behind him Nanay, pink rollers in her hair, still stands on one leg from the throw. Then time lets go: the slipper shoots past the camera, and he runs out of the picture after it.",
         words="", camera="Low, 27 mm. It slides sideways around the frozen moment, then stands still when everything moves.",
         sound="Everything is silent except the slipper: whup, whup, whup. Then all of it at once: wind, feet, the shout."),

    dict(part=1, side="wall", when="Those years", place="The chalk wall", cam="The score",
         text="Isandaang beses niya akong binato. Ni minsan, hindi ako tinamaan.",
         seen="A wall of hollow blocks full of chalk marks in bundles of five. The camera races along them, more and more, until it reaches the hundredth. Buboy leans on the wall beside it like a champion and blows the chalk dust off his fingers.",
         words="", camera="Fast, close along the wall, and it stops hard on his face.",
         sound="A stick rattling along a fence. The tune begins: a small cheeky guitar and a tin can as a drum."),
    dict(part=1, side="yard", when="Those years", place="The aratiles tree",
         text="Ako si Buboy, pinakamakulit sa barangay.",
         seen="His face fills the picture, upside down, and grins. The camera rolls over until he is the right way up and the whole world hangs from the sky: he dangles by his knees from a branch, cheeks full of aratiles.",
         words="", camera="Close, turning half a circle around the line of sight.", sound="The branch creaks. A pop when he spits out a stalk."),
    dict(part=1, side="yard", when="Those years", place="Behind the wash tub",
         text="Batas naming mga bata: huwag kang lilingon!",
         seen="Three children hold court behind an upturned wash tub. Buboy bangs a ladle like a judge, Totoy holds up a drawing of a slipper with wings, Nene nods. Then the shadow of a slipper passes over the tub, and all three are gone. Three clouds of dust hang in the air. On the last word Buboy's head shoots back into the picture, finger raised, eyes shut tight.",
         words="", camera="Straight on, like a school photograph. It does not move, so the joke can.",
         sound="Ladle on tin, three times. Feet. Silence. One more bang on the last word."),

    dict(part=2, side="yard", when="The first time", place="The aratiles tree",
         text="Una, sa puno ng aratiles.",
         seen="Buboy sits on a branch, picks the red fruit and stuffs it into his mouth. Behind him the leaves move, and something thin and green slides between them. It could be a twig.",
         words="1, in yellow", camera="From the front, a little below, a slow push.", sound="Morning birds, chewing. A leaf rustles although there is no wind."),
    dict(part=2, side="yard", when="The first time", place="At the door of the house", cam="Her shout",
         text="“Buboy! Lumingon ka!”",
         seen="Nanay at the washing. She looks up, and her eyes grow wide. She drops the wet sheet, her hand goes down to her foot, and she shouts. To us it is the face of an angry mother.",
         words="", camera="A quick push from her whole figure to her face.", sound="The shout runs around the yard, and every bird stops singing."),
    dict(part=2, side="yard", when="The first time", place="The aratiles tree", cam="The throw",
         text="Siyempre, hindi ako lumingon. Sablay!",
         seen="Buboy puts his fingers in his ears, sings, and ducks. The slipper goes through the leaves above him, and a shower of green comes down. He puts out his tongue. Behind him the thin green thing is gone.",
         words="SABLAY! in red", camera="From the side, still, with room above his head for the slipper.", sound="Whup, whup, leaves. A small thud that nobody asks about. A sad trombone out of a tin can."),

    dict(part=3, side="yard", when="The second time", place="The hammock",
         text="Pangalawa, sa duyan. “Lumingon ka!” Nagtulug-tulugan ako.",
         seen="Noon. Buboy swings in the hammock between two coconut palms. Far behind him Nanay raises the slipper. He sees her, shuts his eyes tight and begins to snore like a grown man. On his belly lies a small round shadow, and it grows.",
         words="2, in yellow", camera="Low, from his feet, gliding along the hammock.", sound="The ropes creak. His very false snoring."),
    dict(part=3, side="yard", when="The second time", place="The hammock", cam="The throw",
         text="Dumaan sa ibabaw ng ilong ko. Sablay ulit!",
         seen="His nose, very large, from the side. The red slipper passes over it so slowly that we can read the pattern of the sole, and his hair bends in its wind. One eye opens and follows it. Then a TOK outside the picture. Behind him a coconut rolls through the yard. He looks at us, shrugs and snores on.",
         words="SABLAY! in red", camera="Very close, 70 mm, half in slow motion.", sound="The turning slipper, deep and slow. TOK. Something heavy rolls away."),

    dict(part=4, side="street", when="The third time", place="The street, in the rain",
         text="Pangatlo, naliligo ako sa ulan.",
         seen="Dusk, and rain like ropes. The street lamps are on, and every puddle shines. Buboy dances under a broken gutter with shampoo on his head. Behind him, from the post, a cable hangs down.",
         words="3, in yellow", camera="Low over the wet road, slowly nearer.", sound="Rain on tin roofs, the gutter, his singing. The guitar plays under water."),
    dict(part=4, side="street", when="The third time", place="The street, in the rain", cam="Her shout",
         text="“Buboy! Lumingon ka!”",
         seen="Nanay runs out into the rain without an umbrella, the slipper already in her hand. A blue flash lights her face from the front. It could be lightning.",
         words="", camera="The same quick push as in shot 6.", sound="The shout through the rain. A short crackle, and no thunder."),
    dict(part=4, side="street", when="The third time", place="The street, in the rain", cam="The throw",
         text="Lumampas, at namatay ang ilaw sa buong kalye.",
         seen="The slipper flies low over the water. Buboy hops aside, and it goes past his hip, out of the picture. A hard CLACK. Then the lamps go out, one after the other, down the whole street, and the last one is the one above him.",
         words="", camera="Ahead of him, going back along the street as the lamps die.", sound="Whup, whup, CLACK. Each lamp is one note, lower and lower."),
    dict(part=4, side="street", when="The third time", place="The street, no light",
         text="Sablay na nga, nag-brownout pa!",
         seen="Black. Two white eyes and a grin with one tooth missing. The eyes look left, look right, and look at us. Two more pairs of eyes open beside them: Totoy and Nene.",
         words="SABLAY! in red, glowing a little", camera="Still.", sound="Rain, very near. Three children giggle in the dark."),

    dict(part=5, side="wall", when="Those years", place="The chalk wall", cam="The score",
         text="Nanay, zero. Buboy, isandaan.",
         seen="Now we see the whole wall. Two columns: NANAY with one round zero, BUBOY with a hundred marks. Totoy lifts his arm like a boxing referee, Nene throws leaves. Far behind them Nanay walks across the yard barefoot, picks up her slipper and holds a hand to her heart. Nobody turns round.",
         words="NANAY 0 and BUBOY 100, in chalk", camera="From the last mark back until all of it is in the picture.", sound="A cheer from three throats, a tin can for the bell. The tune stops with its nose in the air."),
    dict(part=5, side="yard", when="Year after year", place="The doorstep", tag="[softly]",
         text="Lumaki ako, at napudpod ang tsinelas.",
         seen="The doorstep, and the light races round it from morning to night. Beside the red slippers stand small bare feet, then school shoes, then basketball shoes, then the shoes of a man. The slippers grow thin and pale, and one strap is tied with wire.",
         words="", camera="Still, close to the ground.", sound="The tune, slower, on one guitar. Doors, feet, a rooster, night, a rooster."),

    dict(part=6, side="street", when="A fiesta night, years later", place="The street", tag="[warm]",
         text="Isang pista, sa tumbang preso: sampung hagis ko, sampung sablay.",
         seen="The same street, dry and full of paper flags and coloured bulbs. In a chalk circle stands one tin can. Buboy, a grown man now, throws slipper after slipper. They lie everywhere: on the roof, in the flags, on the head of a very patient dog. The can has not moved.",
         words="", camera="On the ground behind the can, looking at him through a rain of slippers.", sound="A brass band two streets away. Slippers on tin, wood, cloth, and one small bark."),
    dict(part=6, side="street", when="A fiesta night, years later", place="The other end of the street",
         text="“Tabi, anak.” Hinubad ni Nanay ang tsinelas.",
         seen="At the far end Nanay gets up from her plastic chair. The crowd parts. Seen from the ground, like a duel in an old western: her hem, her hand, her fingers that move once, and the old slipper with the wire.",
         words="", camera="On the ground beside her foot, with the can tiny in the distance.", sound="The band breaks off. Somebody whistles two notes. Paper flags in the wind."),
    dict(part=6, side="street", when="A fiesta night, years later", place="The street", cam="The throw", hold=.2,
         text="Isang hagis. Lipad ang lata!",
         seen="We fly behind the slipper: under the flags, between two children, over the dog, all the way down the street. It meets the can. The can goes up past the bulbs, past the roofs, and crosses the moon.",
         words="SAPUL! in yellow", camera="Right behind the slipper, one unbroken flight, then straight up after the can.", sound="Whup, whup, whup, and TANG, the first clean note of the film. It rings on."),
    dict(part=6, side="street", when="A fiesta night, years later", place="The street",
         text="“'Nay, asintado ka pala! E bakit sa akin, laging sablay?”",
         seen="His mouth hangs open. The can comes down behind him, and he does not even hear it. He laughs, points at the can, points at himself, and then he hears his own question.",
         words="", camera="On both of them, Nanay in front, already putting her slipper on again.", sound="The can on the road. His laugh, a little too long."),
    dict(part=6, side="street", when="A fiesta night, years later", place="The street", hold=1.3, tag="[softly]",
         text="“Anak, sino'ng may sabing ikaw ang inaasinta ko?”",
         seen="Nanay looks up at him. One eyebrow, half a smile, as if it had never been a secret. In the silence his own smile goes out, and the camera moves into his eye, where something red and small begins to turn.",
         words="", camera="Close on her, then on him, slowly into his eye.", sound="The fiesta sinks away. Then nothing for a second and a half, only whup, whup."),

    dict(part=7, side="truth", when="The first time", place="The aratiles tree, from behind", cam="The throw",
         text="Sa puno, may ahas.",
         seen="The same branch, but we stand behind Buboy. A green snake hangs a hand's width from his neck, mouth open. The slipper comes through the leaves and meets it on the nose. It drops with stars in its eyes. Buboy, in front, puts out his tongue.",
         words="SAPUL! in yellow", camera="The other side of shot 7.", sound="Shot 7 again, note for note. Where the small thud was, a clean TANG."),
    dict(part=7, side="truth", when="The second time", place="The hammock, from above", cam="The throw",
         text="Sa duyan, may nahuhulog na niyog.",
         seen="We fall together with a coconut, straight at a snoring face. The slipper comes in from the side and knocks it out of the picture. TOK. Buboy shrugs and snores on.",
         words="SAPUL! in yellow", camera="From the crown of the palm, falling with the coconut.", sound="The air of a long fall. TOK, and the same rolling as in shot 9."),
    dict(part=7, side="truth", when="The third time", place="The street, from behind", cam="The throw",
         text="Sa ulan, may putol na kable. Kaya pinatay niya ang ilaw.",
         seen="Behind the dancing boy the end of the cable jumps in the water, and blue sparks run over the puddle toward his bare heels. The slipper goes past his hip and hits the big switch on the post. The sparks die one step behind him.",
         words="SAPUL! in yellow", camera="The other side of shot 12, low over the water, racing the sparks.", sound="The crackle, nearer and nearer. CLACK. Rain."),
    dict(part=7, side="truth", when="Those years", place="The chalk wall", cam="The score",
         text="Isandaang hagis. Isandaang tama.",
         seen="Mark after mark on the wall lights up yellow, faster and faster. Between them three more throws flash by: a goose with a slipper in its beak, a flower pot off a window sill, a bicycle without brakes. The marks pour over into the other column.",
         words="100, in yellow, under NANAY", camera="Along the wall as in shot 2, the other way.", sound="TANG, TANG, TANG, a whole scale of them, and the last one stays in the air."),

    dict(part=8, side="street", when="The fiesta night", place="The street", tag="[sad] [softly]",
         text="“Bakit hindi mo sinabi, 'Nay?”",
         seen="He holds the dented can in both hands. The lights behind him are only soft spots now. He looks eight years old again.",
         words="", camera="Close on him.", sound="The band, far away, plays the tune slowly."),
    dict(part=8, side="street", when="The fiesta night", place="The street", hold=.5,
         text="“Lagi kong sinasabi, anak: lumingon ka.”",
         seen="She puts his collar straight, as she did when he was small, and says it again, this time without shouting. It is the gentlest sentence of the film.",
         words="", camera="Close on her, at the height of his eyes.", sound="Her voice, a little cloth, crickets."),
    dict(part=8, side="truth", when="The first time", place="At the door of the house", cam="Her shout",
         text="Akala ko, galit siya. Takot pala.",
         seen="Shot 6 again: the same shout, the same face. This time the camera goes on, sideways and back. Her knees shake, one foot is bare, and her other hand is pressed to her heart. It was never anger.",
         words="", camera="The push of shot 6, and then further, where it stopped before.", sound="The shout without its echo, as if we stood beside her. Her breath."),
    dict(part=8, side="truth", when="Those years, evening", place="The yard", hold=1.1,
         text="At ni minsan, hindi ako lumingon.",
         seen="In front, small Buboy runs toward us, laughing, and out of the picture. The camera stays. Behind him Nanay drops to her knees, breathes out, and wipes her eyes with the hem of her dress. Then she gets up and walks barefoot across the yard to fetch her slipper.",
         words="", camera="Still, long after he has gone.", sound="His laugh, further and further away. Then a second of nothing."),

    dict(part=9, side="today", when="Today, before sunrise", place="In front of the gate", tag="[warm]",
         text="Ngayon, malabo na ang mata ni Nanay, at pa-abroad na ako.",
         seen="Everything is soft and blurred, because we look through her eyes: a yellow spot, and beside it something big and dark. Then we see her at the gate, grey, with glasses, and Buboy with a backpack and a suitcase on his way to the tricycle.",
         words="", camera="Her view, out of focus, then from the street toward the gate.", sound="A tricycle waits with its engine running. A rooster. Suitcase wheels on gravel."),
    dict(part=9, side="today", when="Today, before sunrise", place="In front of the gate", cam="Her shout",
         text="“Buboy! Lumingon ka!”",
         seen="Old Nanay, one hand on the gate post, the other already with the slipper in the air. It is the same shout and the same stand on one leg, only slower and smaller.",
         words="", camera="The same push as in shots 6 and 11, slowly.", sound="The shout, thinner now. No echo."),
    dict(part=9, side="today", when="Today, before sunrise", place="The street", cam="The throw",
         text="Sa unang pagkakataon, sapul ako.",
         seen="The old slipper wobbles through the air in a high tired arc, drops, and bumps softly against his backpack. He stops with one foot in the air, his shoulders up around his ears, just like the boy he was.",
         words="SAPUL! in yellow", camera="From the side, going with the slipper.", sound="Whup. Whup. Pok. The suitcase wheels stop."),
    dict(part=9, side="today", when="Today, before sunrise", place="The street", hold=.5,
         text="Kaya lumingon ako.",
         seen="Close from the front. For the first time in the whole film Buboy turns round, and the camera turns with him.",
         words="", camera="Half a circle with his face, until we look where he looks.", sound="The engine goes quiet. One held note."),
    dict(part=9, side="today", when="Today, before sunrise", place="In front of the gate",
         text="Walang ahas. Walang niyog. Si Nanay lang.",
         seen="What he sees: the tree, empty. The palms, still. The sun just coming up behind the house, and in the middle of the street one small old woman with one bare foot.",
         words="", camera="Three looks, tree, palm, Nanay, each a little nearer.", sound="A leaf. A rope. Then her breath."),
    dict(part=9, side="today", when="Today, before sunrise", place="In front of the gate", hold=2.4, tag="[sad] [softly]",
         text="“Patingin nga ulit ng mukha mo, anak.”",
         seen="She screws up her eyes behind her glasses and smiles, and a tear runs down beside it. Both her hands are already looking for his face. Then, without a word: he kneels down in the road and puts the slipper on her foot, and she takes his face between her hands, brings it very near and looks at it.",
         words="", camera="Close on her, very slowly nearer. A cut in the silence, from the slipper up to both faces.", sound="Only her voice. Then the tune, whole for the first time, on one guitar."),
    dict(part=9, side="wall", when="Today", place="The chalk wall", cam="The score", tag="[warm]",
         text="Isandaang hagis para iligtas ako. Isa, para lumingon ako.",
         seen="The old wall, the chalk almost gone. With his sleeve the grown Buboy wipes away the zero under NANAY and writes 100. Then he thinks, looks at his mother, and makes it 101.",
         words="NANAY 101, in chalk", camera="Close on the chalk, then back to him.", sound="Chalk on stone. The tune finds its last note but one."),

    dict(part=10, side="wall", when="Today", place="The chalk wall", tag="[warm] [curious]",
         text="Ikaw, anong sigaw ng nanay mo ang naririnig mo pa rin?",
         seen="Both lean against the wall, shoulder to shoulder, in the first sun. The question comes in line by line beside them and stays. In the last second Nanay slips off her slipper, weighs it in her hand and looks at Buboy. His eyes grow wide, and the film can begin again.",
         words="the whole question, as the end card", camera="Holds, drifting very slightly.", sound="The last note. Birds. Then one whup, and the film is back at its first second."),
]

STRUCTURE = [
    "One question opens the film, and the twist answers it with the same words. “Bakit laging sablay?” comes back in line 19, and line 20 turns it round.",
    "Three throws, each one bigger: a tree, a hammock, a whole street without light. Then the same three from behind, faster. Everything we need was already in the picture.",
    "“Lumingon ka” is heard five times: three times as a scolding, once explained, and once answered. “Sablay” belongs to the first half, “sapul” to the second.",
    "A joke for seventy seconds, then a silence of a second and a half, then the truth. The film gets quieter from there to the end.",
    "The last second leads into the first, so the film can run again without a gap.",
]
PAIRS = {
    "The throw": "three times a miss, then a hit, then the same three as hits, and at last one that is meant for him",
    "Her shout": "anger, anger, fear, and in the end love, always in the same picture",
    "The score": "a hundred to nothing, turned round, and then one more",
}
# (why, how the film does it)
REACH = [
    ("The first second is already the action.", "No logo and no greeting. A slipper as big as the screen, a terrified boy, and a question that sounds wrong. The guides I read say that the first two or three seconds decide who stays."),
    ("One question stays open until the middle.", "Why does she always miss? Whoever wants to know has to stay until about {TWIST}. A small joke or a hint every few seconds keeps the wait short."),
    ("It is worth watching twice.", "The snake, the shadow, the flash and her eyes are all in the first half. After the twist people go back and look for them."),
    ("One sentence people want to send to somebody.", "“Patingin nga ulit ng mukha mo, anak.” The guides say that private shares count for more than likes, and this is a film for a mother, or for a son who works abroad."),
    ("The question at the end is easy to answer, and nobody answers it with one word.", "The guides also say that longer comments count for more. A mother's own shout is funny to type and funny to read."),
]
REACH_SOURCES = [
    ("SocialPilot on the Facebook algorithm", "https://www.socialpilot.co/blog/facebook-algorithm"), ("PostPrism on how Facebook ranks posts", "https://postprism.app/blog/how-facebook-algorithm-works"),
    ("ViralClips, a guide to Facebook Reels", "https://www.viralclips.video/blog/guides/facebook-reels-guide"), ("Schedulifyx on ranking in 2026", "https://schedulifyx.com/blog/facebook-algorithm-2026-ranking-guide"),
]
# what is new about the people: (what, how)
LOOK = [
    ("Faces that act.", "The old faces were drawn on flat. Now eyes, lids, brows, cheeks, nose, teeth and tongue are modelled and move one by one. They blush, they wrinkle their foreheads, and tears run down."),
    ("Nobody looks like anybody else.", "Hair in single locks, pink rollers, braids, a bun, glasses, plasters, a missing tooth, a dress with flowers. You know each one from the outline."),
    ("A world with air in it.", "Real sun and sky, clouds with volume, thousands of single leaves, a tin roof with rust, dust under running feet, motion blur."),
    ("Still our blocks.", "Square heads and simple bodies, our own design. No Roblox figures, names or logos."),
]

# (word, how to say it, why it is on the list)
MUST = [
    ("sablay", "sab-LAY", "“A miss”, the first key word. SAB-lay is washing on a line."),
    ("galit", "ga-LIT", "“Angry”. GA-lit is the noun, “anger”."),
    ("Takot", "ta-KOT", "“Afraid”: he thought she was angry, and she was afraid. With the stress on the first syllable it is the noun, “fear”."),
    ("putol", "pu-TOL", "“Cut through”, about the cable. PU-tol is a piece, or a word for a brother."),
    ("tama", "TA-ma’", "“A hit”, and also “right”. The line needs both meanings."),
    ("binato", "bi-na-TO", "“Threw at”. It comes from ba-TO, with the stress at the end."),
    ("Tabi", "ta-BI", "“Step aside.” TA-bi is what you say to the spirits: tabi-tabi po."),
    ("pala", "pa-LA", "“So it turns out”. PA-la is a shovel."),
]
CHOICE = [
    ("Sapul", "sa-PUL", "The second key word: a direct hit. It also stands in the picture, in big letters. The KWF dictionary prints sapol; I took the spelling I see more often. Which one do you want?"),
    ("asintado", "a-sin-TA-do", "Somebody who never misses. It belongs to inaasinta in the next line, so I would like to keep both."),
    ("aratiles", "a-RA-ti-LES", "The KWF dictionary has two strong syllables here. Or do you say aratilis, sarisa or datiles?"),
    ("tumbang preso", "tum-BANG PRE-so", "Or tumba lata?"),
    ("Nagtulug-tulugan", "nag-tu-LUG-tu-LU-gan", "Pretended to be asleep. A long word for the voice; if it trips, I would say “Nagkunwari akong tulog”."),
    ("hagis", "HA-gis", "A throw. “Bato” is what people say too, but it is also a stone and a drug."),
    ("nag-brownout", "nag-BRAWN-awt", "The English word, said the Filipino way."),
    ("pa-abroad", "pa-ab-ROD", "Or “paalis na ako, pa-abroad”?"),
]

# (lines, what the film says, evidence, [(source, link)])
FACTS = [
    ([1, 2], "A mother throws her slipper, and she always misses.",
     "The joke everybody knows is the opposite: Filipino mothers never miss. One blogger writes about his own mother, “She never missed her target”, and another calls the tsinelas the Filipino symbol of discipline and punishment. So the first question of the film sounds wrong on purpose.",
     [("Life with Lucy and Fred, October 2013", "http://gilbertcuriosities.blogspot.com/2013/10/life-with-lucy-and-fred.html"), ("Bianca Carague on the tsinelas", "https://bianca-carague.com/posts/tsinelas-the-filipino-symbol-of-discipline-and-punishment")]),
    ([16, 17, 18], "Tumbang preso: one can, and everybody throws a slipper.",
     "The can stands in a small circle, a few metres from the line where the players stand. One player, the taya, guards it, and the others try to knock it over with their slippers. It is also called tumbang lata.",
     [("Wikipedia: Tumbang preso", "https://en.wikipedia.org/wiki/Tumbang_preso"), ("KAMI: how to play it", "https://kami.com.ph/112149-how-play-tumbang-preso-philippines.html")]),
    ([3, 5], "A child in an aratiles tree.",
     "Under Panlasang Pinoy's text about the fruit, “Remembering the Child in You”, readers tell how they climbed the tree at home or at a neighbour's. One of them fell when the branch broke under her.",
     [("Panlasang Pinoy", "https://panlasangpinoy.com/aratilis-remembering-the-child-in-you/"), ("Radar.ph: the sweet childhood fruit", "https://radar.ph/aratiles-the-sweet-childhood-fruit-that-may-be-unfamiliar-to-todays-generation/")]),
    ([22], "A falling coconut is a real danger.",
     "A hospital in Papua New Guinea counted nine people in four years who had been hit by a falling coconut, out of 355 injured patients. All nine lived. The famous “150 deaths a year” has no real source, so the film does not use it.",
     [("Barss, Journal of Trauma, 1984", "https://www.semanticscholar.org/paper/Injuries-due-to-falling-coconuts.-Barss/fca4c68a5b82c236593b56430bf559da3e5d8b42"), ("The Straight Dope on the 150 deaths", "https://www.straightdope.com/21343538/are-150-people-killed-each-year-by-falling-coconuts")]),
    ([23], "A broken cable in the water, and she turns the power off.",
     "In August 2026 Meralco told people in flooded places to stay away from fallen power lines and to turn off the main switch, with dry hands and feet. Nanay is wet, so she does not touch the switch. She throws a rubber slipper at it from far away. That is a toy film and not advice, and I would put one line about it in the caption.",
     [("Context.ph on Meralco's advice, 29 August 2026", "https://context.ph/2026/08/29/meralco-crews-brace-for-monsoon-power-outages/")]),
    ([20, 21], "How new is the story?",
     "Seven searches found no film, advert or post in which the mother was aiming at something else all along. That does not prove that there is none. The nearest ones: “Tsinelas” by TheJoshAries, an action comedy; Elrish Jay Felamin's short story “Tsinelas”, about slippers for a child who has died; and Safeguard's “Para sa OA kong Nanay” from 2016, in which a child understands a fussing mother late. That advert was seen almost four million times in six days.",
     [("TheJoshAries, Tsinelas", "https://www.youtube.com/watch?v=-W7c8fUZN6o"), ("Felamin's Tsinelas, a review", "https://medium.com/@11ruiz.b301/the-tragic-confluence-of-poverty-and-mourning-in-elrish-jay-felamins-tsinelas-e6458eae109a"), ("The Philippine Star, 10 May 2016", "https://www.philstar.com/lifestyle/health-and-family/2016/05/10/1581847/safeguards-para-sa-oa-kong-nanay-goes-viral")]),
]
LEFT_OUT = [
    "A slipper that hits a child. It never touches the boy, not even as a joke. The only time it meets him, he is a grown man, and it lands on his backpack.",
    "Praise for hitting children. Nobody in the film says that it made him a better person.",
    "The proverb about the one who does not know how to look back at where he came from. The film is built on it, but nobody says it.",
    "Blood, a bite, an electric shock. Every danger stops a step before him.",
    "“Hango sa totoong pangyayari” and #DailyFacts in the caption: the story is fiction.",
]

# (name, why)
TOPICS = [
    ("Ang Tsinelas ni Nanay",
     "Chosen. Every Filipino knows the flying slipper, so nobody needs an explanation. The film is a comedy for seventy seconds, then one sentence turns all of it round, and the end belongs to every family that has somebody abroad. It is full of action, which is what the blocky people do best, and it can be posted on any day and again on Mother's Day."),
]

PLACES = ["The yard: the house with its porch, the washing, the aratiles tree, and the hammock between two coconut palms. Already built for the look test", "The chalk wall at the side of the yard. Built too",
          "The street in front of the gate, three times: in the rain at dusk, full of flags and bulbs at the fiesta, and empty before sunrise", "The doorstep, for the years that go by"]
PEOPLE = ["Buboy at eight: yellow sando, blue shorts, barefoot, two plasters, one tooth missing. Today: yellow shirt and jeans. Whoever wears yellow is the narrator", "Nanay: a teal duster with white flowers and pink rollers in her hair. At the fiesta her hair is in a bun. Today it is grey, she wears glasses, and the same duster has faded",
          "Totoy, green stripes, and Nene, pink dots and braids. They keep the score", "At the fiesta a few neighbours, some children and one patient dog", "One snake, one goose, one coconut"]
OBJECTS = ["The red slipper. New and bright in the first half, worn thin and tied with wire in the second. In the first half it always seems to miss. In truth it hits a hundred times, then a can, then him.",
           "The chalk. It counts the misses (2 and 14), then the hits (24), and at the end it puts the score right (35).",
           "The can. It is the drum of the music from the first minute, and only at line 16 do we see it."]
SOUND = ["Music made for this film, no samples: a small guitar, a tin can as a drum, a whistle.",
         "The slipper has its own sound, whup, whup, whup. In the silence after the twist it is the only thing we hear.",
         "Every miss ends in a dull sound outside the picture. In the second half the same places ring: TANG.",
         "“Lumingon ka” has four notes. The tune plays them again and again, and only shot 34 finishes them.",
         "Three silences: after the twist (20), after “hindi ako lumingon” (28), and after “anak” (34), where he puts the slipper on her foot."]
DRAMATISED = ["Everything. The family, the score and the hundred throws are invented.",
              "The switch on a post that turns off a whole street. I have not checked whether such a thing exists anywhere; in a toy world it has to be one big lever.",
              "The snake is a toy snake and not a real kind.",
              "Everyone is a blocky toy figure made in Blender, of our own design: no Roblox characters, logos or names."]
UNCHECKED = ["No fluent speaker has read this script yet.",
             "The times are a prediction. On earlier films the voice was up to 7 seconds shorter or 3 seconds longer. If Ramon reads slowly, I will shorten the pauses to stay under 2:15.",
             "Walking, hugging, speaking lips, rain and night with the new people. The look test shows faces, a run and a throw in sunlight; the rest comes with the film.",
             "How [curious] and [warm] sound on a comedy. Both were used with Ramon before, but no film of ours was this funny for this long.",
             "The sources for the story's details were read as search excerpts or short quotes, not page by page."]
