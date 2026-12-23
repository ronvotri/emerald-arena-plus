"""Arena Plus: readable small text in the arena and on the EXP panel.

Stock 0.13.0 letters its panels with a private 3x5 alphabet of A-Z and digits, so
every other character silently vanishes: accents, and lower-case nicknames too.
The EXP panel now uses Emerald's small font. The Vietnamese build also uses it for
the ball messages and the pause help; English fits the stock lettering there.
"""
from __future__ import annotations

from pathlib import Path

EXP_TEXT = '''static u32 ExpText(u32 *tiles,u32 x,u32 y,const u8 *text)
{
    while(*text!=EOS)
    {
        u32 glyph=*text++,width,row,col;
        const u16 *src;
        if(glyph==CHAR_EXTRA_SYMBOL)glyph=0x100|*text++;
        width=gFontSmallLatinGlyphWidths[glyph];
        src=gFontSmallLatinGlyphs+glyph*32;
        if(x+width>125)break;
        for(row=0;row<13;row++)
        {
            u32 bits=src[row<8?row:row+8];
            u32 mask=sHudRowMask[bits>>8]|(sHudRowMask[bits&255]<<16);
            for(col=0;col<min(width,8);col++)
                if((mask>>(col*4))&15)ExpPixel(tiles,x+col,y+row,2);
        }
        x+=width;
    }
    return x;
}
'''


def apply(ws: Path, replace, vietnamese: bool) -> None:
    quality = ws / "src/arena_quality.inc"
    text = quality.read_bytes().decode("utf-8").replace("\r\n", "\n")
    start = text.index("static void ExpText(")
    end = text.index("\n}\n", start) + 3
    quality.write_bytes((text[:start] + EXP_TEXT + text[end:]).encode("utf-8"))
    replace(quality, [
        ("        ExpText(tiles,6,4,text);\n", "        x=ExpText(tiles,6,1,text);\n"),
        ("StringCopy(end,sQualityExp);ExpText(tiles,6,11,text);\n",
         "StringCopy(end,sQualityExp);\n"
         "        if(sFieldLevel[i])ExpText(tiles,x+6,1,text);else ExpText(tiles,6,13,text);\n"),
        ("            ExpText(tiles,6,19,text);\n", "            ExpText(tiles,6,13,text);\n"),
        ("        ExpText(tiles,6,4,sFieldCaughtName);\n", "        ExpText(tiles,6,1,sFieldCaughtName);\n"),
    ])
    # The level was written at a fixed offset, past the terminator of a shorter label.
    replace(ws / "src/arena_hud.inc", [
        ("        StringCopy(text,sQualityLevel);\n        ConvertIntToDecimalStringN(text+4,mon->level,",
         "        ConvertIntToDecimalStringN(StringCopy(text,sQualityLevel),mon->level,")])
    arena = ws / "src/realtime_arena.c"
    replace(arena, [
        ("        u32 glyph=*text++,width=gFontSmallLatinGlyphWidths[glyph],row;\n"
         "        const u16 *src=gFontSmallLatinGlyphs+glyph*32;\n",
         "        u32 glyph=*text++,width,row;\n        const u16 *src;\n"
         "        if(glyph==CHAR_EXTRA_SYMBOL)glyph=0x100|*text++;\n"
         "        width=gFontSmallLatinGlyphWidths[glyph];\n        src=gFontSmallLatinGlyphs+glyph*32;\n")])
    if not vietnamese:
        return
    replace(arena, [
        # one more tile row for the help line, so it clears the fourth move
        (".width = 28, .height = 9, .paletteNum = 0, .baseBlock = 91 }", ".width = 28, .height = 10, .paletteNum = 0, .baseBlock = 91 }"),
        (".width = 30, .height = 2, .paletteNum = 0, .baseBlock = 343 }", ".width = 30, .height = 2, .paletteNum = 0, .baseBlock = 371 }"),
        ("            HudTinyWindow(1,7,67,help,7,52);\n", "            PrintPopup(7,66,help,7);\n"),
        ("        else HudTinyWindow(1,5,67,sQualityTabs,7,52);\n", "        else PrintPopup(5,66,sQualityTabs,7);\n"),
    ])
    replace(ws / "src/arena_capture.inc", [
        ('_("A: THROW   B: CANCEL")', '_("A: ném   B: thôi")'),
        ('_("A SHINY POKEMON!")', '_("Gặp Pokémon SHINY!")'),
        ("        WindowRect(2,5,7,230,9,11);\n        WindowRect(2,6,7,228,1,1);\n",
         "        // accents need a taller strip, only while a message shows\n"
         "        WindowRect(2,5,notice?1:7,230,notice?15:9,11);\n        WindowRect(2,6,notice?1:7,228,1,1);\n"),
        ("            HudTinyWindow(2,9,10,sCaptureMessages[sCapture.message],4,36);\n",
         "            PrintWindow(2,9,2,sCaptureMessages[sCapture.message],4);\n"),
        ("            HudTinyWindow(2,154,10,text,4,17);\n", "            HudTinyWindow(2,154,7,text,4,17);\n"),
    ])
