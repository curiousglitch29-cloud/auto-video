# Curious Glitch - setup guide (Hinglish)

Is repo me jo hai:

- `make_video.py` - video banata hai (Hindi awaaz, English captions, cartoon host, zoom/pop-ups/sound effects)
- `upload_youtube.py` - video YouTube par upload karta hai
- `topics.json` - 30 daily Shorts ki scripts
- `long_topics.json` - hafte wali long videos ki scripts (abhi 2)
- `.github/workflows/daily.yml` - roz subah 9:00 baje (India time) Short
- `.github/workflows/weekly.yml` - har Sunday 11:00 baje (India time) long video
- `get_refresh_token.py` - sirf ek baar token nikalne ke liye (already ho chuka)

## Step A: Files GitHub par upload karo (ek baar)

1. Is zip ko extract karo. Ek folder `auto-video` milega.
2. github.com par apna **auto-video** repo kholo (private wala).
3. **Add file > Upload files** dabao.
4. Folder ke **andar ki saari files aur `.github` folder** drag karke page par chhod do.
   `client_secret.json` ko upload **mat** karna.
5. Neeche **Commit changes** dabao.
6. Repo me `.github/workflows/daily.yml` aur `weekly.yml` dikhni chahiye. Nahi dikhein to `.github` folder alag se drag karke dobara upload karo.

## Step B: Pehla test (private video)

1. Repo ke upar **Actions** tab kholo.
2. Pehli baar ek button aayega, "I understand my workflows, go ahead and enable them". Use dabao.
3. Left me **Daily Short** chuno.
4. **Run workflow** dabao. **privacy** me `private` rehne do. **topic** me `venus-day` likho. Phir hara **Run workflow** dabao.
5. 10 se 15 minute baad uske aage hara tick aana chahiye.
6. YouTube Studio > Content me ek **Private** video dikhegi. Use kholkar dekho aur **awaaz sunkar** batao ki kaisi lagi.

Red cross aaye to us run par click karke last step ke error ka text Claude ko bata do. Secrets mat bhejna.

## Step C: Long video ka test

1. Actions > **Weekly long video** > **Run workflow** (privacy `private`).
2. 30 se 60 minute lag sakte hain. Hara tick aaye to Studio me private long video dekho.

## Step D: Public karo

Test videos achhi lagein to:

1. Repo me **Settings > Secrets and variables > Actions > Variables** tab.
2. **New repository variable**: Name `YT_PRIVACY`, Value `public`.
3. Ab roz aur har hafte ki videos apne aap public upload hongi.

## Awaaz badalni ho

Variables me `TTS_VOICE` naam se ek variable banao.

- Male: `hi-IN-MadhurNeural` (default)
- Female: `hi-IN-SwaraNeural`

Speed ya pitch badalni ho to Claude se bolo.

## Roz kya hota hai

1. Aaj ki date ke hisaab se `topics.json` se ek topic chunta hai.
2. Hindi awaaz banata hai, video render karta hai, English captions lagata hai.
3. Title, description aur tags apne aap lagte hain. Long video ka thumbnail bhi apne aap banta hai.
4. YouTube par upload.

30 scripts ke baad topics dobara se shuru ho jate hain. Isliye har mahine naye scripts Claude se mangwao aur `topics.json` replace kar do (repo me file kholo, pencil icon, paste, commit).

## Agar kuch toote

- **Login expire / "invalid_grant":** Google Cloud me app **In production** hona chahiye. Phir `get_refresh_token.py` dobara chalao aur `YT_REFRESH_TOKEN` secret badlo.
- **Video private reh jati hai:** naye API project ki videos YouTube kabhi-kabhi private kar deta hai jab tak audit na ho. Studio me ek click se public kar sakte ho.
- **Quota:** YouTube API roz kuch hi uploads allow karta hai. Roz 1 Short aur hafte me 1 long video iske andar hai.
- **Voice nahi bani:** `REQUIRE_TTS` ki wajah se workflow fail ho jata hai, silent video upload nahi hoti. Dobara Run workflow karo.

## Safety

- `client_secret.json` aur token wali values kisi ko mat dena, chat me bhi nahi.
- `client_secret.json` ko OneDrive se hata do (Documents folder OneDrive se sync hota hai).
- Agar token kabhi leak ho jaye: myaccount.google.com/connections par app ka access hata do, phir `get_refresh_token.py` dobara chalao aur secret badlo.

---

## Update v3 (zyada engaging video)

Naye zip me `scenes.py` (nayi file), updated `make_video.py`, `topics.json` aur `upload_youtube.py` hain.
GitHub repo me inhe **replace** karna hai:
1. Repo kholo > **Add file > Upload files**.
2. Zip extract karke **andar ki saari files** drag karo (`scenes.py` bhi). `.github` folder dobara upload karne ki zaroorat nahi, workflows wahi rahenge.
3. **Commit changes** dabao. Purani files same naam se replace ho jayengi.
4. Actions > **Daily Short** > Run workflow, privacy `private`, topic `stardust` se test karo aur Hindi awaaz sunkar batao.

## Awaaz badalna
Default awaaz `hi-IN-MadhurNeural` (male), speed `+18%`. Badalne ke liye repo me Settings > Secrets and variables > Actions > Variables:
- `TTS_VOICE` = `hi-IN-SwaraNeural` (female)
- `TTS_RATE` = `+12%` (dheemi) ya `+25%` (tez)
Variable hata do to default wapas aa jata hai. `voice_test.py` apne PC par chalakar awaazein pehle sun sakte ho.

---

## Update v4: Engineering content ("How things are built")
- `topics.json`: 30 naye detailed Shorts (pul, baandh, surang, skyscraper, ship, rail, concrete wagairah), har ek me 9-10 lines.
- `long_topics.json`: 4 lambi videos (bridges, dams, tunnels, skyscrapers), har ek me 28-29 lines. Hafte me ek, chaar hafte chalengi.
- `scenes.py`: 14 nayi animated scenes (bridge, dam, tunnel, building, gear, crane, quake, bolt, thermo, road...).
- Purani science scripts `topics_old.json` aur `long_topics_old.json` me safe hain. Wapas chahiye ho to unka naam badalkar `topics.json` / `long_topics.json` kar do.
- Upload: zip extract karke andar ki saari files repo me **Add file > Upload files** se daalo, **Commit changes** dabao. `.github` dobara daalne ki zaroorat nahi.

## v5: roz 2 Shorts + har video ka alag music aur editing
- **Timing:** Daily Short ab 2 baar chalta hai: subah 9:00 aur shaam 7:00 (India time). GitHub kabhi ek ghanta late chalata hai. Dono slot alag topic uthate hain.
- **30 topics = 15 din** (roz 2). Uske baad naye scripts mangwane honge.
- **Mood:** har topic me `"mood"` hai: epic, mystery, playful, tense, chill, hype. Mood se music (tempo, dhun, drums), cut speed, zoom, shake, transition aur caption ka rang badalta hai. Har video ki dhun thodi alag bhi hoti hai.
- Mood badalna ho to `topics.json` me us topic ka `"mood"` badal do.
- Apna music chahiye to `music.mp3` repo me daalo (sab videos me wahi lagega).

## v6: naye backgrounds aur cover
- **8 backgrounds** (rays, stripes, dots, blueprint grid, rings, zig-zag, soft blobs) + depth (glow aur vignette). Upar mood ke hisaab se chalta hua effect: hype/tense me speed streaks, playful me confetti, epic me embers, mystery me twinkling stars, chill me clouds.
- **Cover:** har Short ka apna cover banta hai (bada title, scene icon, sticker, host ka alag pose/jagah). Cover video ke **pehle 5 frames** me bhi lagta hai, to channel grid me wahi dikhta hai. Upload ke baad YouTube thumbnail bhi set karne ki koshish hoti hai.
- Cover ka title `topics.json` me `"thumb"` se badal sakte ho (nahi ho to `"title"` use hota hai).

## Awaaz ko aur utsahit karna
Default ab: pitch `+6Hz`, volume `+12%`, speed `+18%`, hook aur sawal wali lines aur oonchi. Aur badhana ho to GitHub Variables me `TTS_PITCH` (jaise `+10Hz`) aur `TTS_RATE` (jaise `+22%`) banao. Zyada oonchi pitch par awaaz chipmunk jaisi lag sakti hai, to dheere dheere badhao.
