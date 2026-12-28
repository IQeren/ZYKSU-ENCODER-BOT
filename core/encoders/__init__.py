from . import enc1, enc2, enc3, enc4, emoji, number

TOOLS = {
    "ENC 1": ("Password Encoder", enc1),
    "ENC 2": ("Shuffle Base64 Encoder", enc2),
    "ENC 3": ("Digits + SO Fallback Encoder", enc3),
    "ENC 4": ("Omega Final Base64 Encoder", enc4),
    "EMOJI": ("Emoji Encoder", emoji),
    "NUMBER": ("Digits Omega Encoder", number),
}