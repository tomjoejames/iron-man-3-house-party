<p align="center"><img src="media/house-party-formation.jpg" width="100%" alt="House Party Protocol: five armors flying in formation with Iron Man"></p>

<h1 align="center">Iron Man 3: House Party Edition</h1>

<p align="center"><b>Game updated by Tom Joe James</b><br>
A big fan update of the 2013 Android game: a real House Party Protocol, suit changes in mid-air,<br>Tony and JARVIS talking, a new battle mode and a new Stark-style interface.</p>

<p align="center"><a href="../../releases/latest"><b>Download the game (APK)</b></a> · <a href="#install">Install</a> · <a href="#what-is-new">What is new</a> · <a href="#build-it">Build it</a></p>

---

## Watch it

| House Party Protocol | Changing suits in flight |
|:---:|:---:|
| <a href="media/house-party.mp4"><img src="media/house-party.webp" width="420" alt="House Party Protocol, moving preview"></a> | <a href="media/suit-exchange.mp4"><img src="media/suit-exchange.webp" width="420" alt="Suit exchange, moving preview"></a> |
| [Full video with voices](media/house-party.mp4) | [Full video with voices](media/suit-exchange.mp4) |

## What is new

### House Party Protocol
Press one button in Battle mode and five armors come out of the hangar to fight with you.

- **Two fly at your side, three range ahead.** Each one picks its own targets, keeps its own distance, dodges buildings and has its own flying style: Igor is slow and heavy, Shotgun is quick.
- **They look after you.** When your health is low, the two beside you move in front and take part of the hits.
- **They fire together.** Every now and then JARVIS lines them all up on one target.
- **They can be lost.** A damaged armor gets burnt paint, then sparks, then flames. At zero it tumbles out of the sky and blows up. *"Mark 32 is down, sir." "Sending Mark 35."*
- **You can jump into any of them** by tapping its card, as in the final battle of the film.
- **Three scenes:** the launch from the hangar, the formation flight, and the Clean Slate fireworks when you send them home.

<p align="center"><img src="media/house-party-hangar.jpg" width="49%" alt="The armors launch from the hangar"> <img src="media/house-party-battle.jpg" width="49%" alt="Fighting next to five armors"></p>
<p align="center"><img src="media/armor-down.jpg" width="49%" alt="An armor goes down and JARVIS reports it"> <img src="media/clean-slate.jpg" width="49%" alt="Clean Slate: the armors go up in fireworks"></p>

### Suit exchange in mid-air
Pick any suit you own while you fly. Tony calls it, it launches from the hangar, flies up beside you, and its plates close around you while the old suit drifts away. All 32 suits work.

<p align="center"><img src="media/suit-launch.jpg" width="49%" alt="The called suit launches"> <img src="media/suit-up.jpg" width="49%" alt="The plates close"></p>

### Tony and JARVIS
More than 100 conversations with captions, spoken by ElevenLabs stock voices. They react to what is happening: a suit arriving, low health, a boss, a lost armor, a victory. A conversation with Tony is never heard twice while the app is open.

### Battle mode
Less travelling, more fighting. Waves that get harder, with a boss every third wave. The original game is still there as **Classic**, and **Free Play** has obstacles but no enemies.

<p align="center"><img src="media/boss.jpg" width="49%" alt="A boss fight"> <img src="media/home.jpg" width="49%" alt="The home screen with the mode switch"></p>

### And also
- **Both hands:** the left half of the screen fires the left hand, the right half the right hand, with lasers you can drag with two fingers.
- **One world tour:** Santa Monica, Nevada, Yellowstone, New York, China and Space in one flight, with gradual changes from one place to the next.
- **Speed control** with + and −: fly up to 2.5 times as fast.
- **A new interface** in one Stark HUD style, English only, without share buttons and pop-ups.
- **Jukebox:** your own songs in flight, with skip and repeat in the pause menu.
- **Cleaner picture:** smooth edges, glowing reactors, eyes and repulsors, clouds and speed blur. In big fights the picture gets a little softer before the frame rate drops.
- **Paint your own suits:** templates and a guide are in [suit-templates](suit-templates/).
- **Everything is a switch.** Every feature can be turned off in EXTRAS. Cheats such as Invincible are there too, but off by default.

<p align="center"><img src="media/extras.jpg" width="49%" alt="The EXTRAS page"> <img src="media/armors.jpg" width="49%" alt="The armor page"></p>

## Install

1. Download `IronMan3-House-Party-Edition.apk` from [Releases](../../releases/latest) to an Android phone (64-bit, with about 2 GB free).
2. Open it and allow the installation.
3. Already playing an earlier version from here? Install over it and your progress stays. **Do not uninstall it first**, or your progress is deleted.

A different build of the game (signed by somebody else) has to be uninstalled first, and its progress is lost.

## Play the House Party

1. On the home page tap **MODE** until it says **BATTLE**, then **PLAY**.
2. In flight, tap the House Party button at the bottom right, left of the suit button.
3. Tap an armor's card on the left to change into it. Tap the button again to send them home.

## Build it

The scripts change the original game code directly, so they need the base APK, which is not in this repository.

| Part | Files |
|---|---|
| New game code (C, compiled into free space of the original library) | [`companion.c`](mod-src/companion.c) suit exchange, [`party.c`](mod-src/party.c) House Party, [`battle.c`](mod-src/battle.c) waves |
| Patches to the original code | [`patch_lib.py`](mod-src/patch_lib.py) |
| Interface, captions, music (Java) | [`ModMenu.java`](mod-src/ModMenu.java), [`GameButtons.java`](mod-src/GameButtons.java), [`HouseParty.java`](mod-src/HouseParty.java), [`Voices.java`](mod-src/Voices.java), … |
| Everything they say | [`dialogue.txt`](mod-src/dialogue.txt) |
| Pictures, shaders, maps, sounds | the `make_*.py` scripts |

```bash
cd mod-src && PYTHON=python3 ./build.sh
```

It needs the Android SDK, the NDK's clang, Java and Python with `pyelftools`. The signing key is not here either. [What you can edit](What%20you%20can%20edit.md) lists what can be changed and added.

## Good to know

This is an unofficial fan project for private use. Iron Man, the characters and the game belong to Marvel and Gameloft, the songs to their owners. It builds on the community revival by RedMemories, which made the game run on current phones. The voices are stock voices, not copies of the actors. **Please keep this repository private:** the game and its music may not be redistributed.
