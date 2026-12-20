# Apni PC par chalao: python voice_test.py
# Ye alag-alag awaazon ke chhote mp3 samples banata hai, taaki aap sun sako aur apni pasand chun sako.
import asyncio, os
try:
    import edge_tts
except ImportError:
    raise SystemExit("Pehle chalao: pip install edge-tts")

TEXT = "आप अपने शुरुआती सालों में वहाँ थे। फिर भी याद क्यों नहीं? इसे इन्फैंटाइल एम्नेशिया कहते हैं।"
VOICES = [
    "hi-IN-MadhurNeural",
    "hi-IN-SwaraNeural",
    "en-US-AndrewMultilingualNeural",
    "en-US-BrianMultilingualNeural",
    "en-US-AvaMultilingualNeural",
    "en-US-EmmaMultilingualNeural",
]
RATES = ["+12%", "+18%", "+25%"]

async def main():
    os.makedirs("voice_samples", exist_ok=True)
    for v in VOICES:
        for r in RATES:
            name = f"voice_samples/{v}_{r.replace('+','plus')}.mp3"
            try:
                await edge_tts.Communicate(TEXT, v, rate=r).save(name)
                print("ok  ", name)
            except Exception as e:
                print("skip", v, r, "->", type(e).__name__)
                break
asyncio.run(main())
print("Done. 'voice_samples' folder me mp3 files sun lo.")
