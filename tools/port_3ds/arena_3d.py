#!/usr/bin/env python3
"""A 3D arena on the 3DS.

The arena is a magnified GBA picture the port keeps flat. With the 3D slider up
it is drawn as depth planes (status panels in front, Pokemon between, terrain
at the screen), and it is magnified through a picture drawn twice its size, so
that its pixels come out even.

usage: arena_3d.py --tree TREE
"""
from __future__ import annotations

import argparse
from pathlib import Path

SHARP = r'''static bool WindowLightShown(void);
static void SceneOn(C3D_RenderTarget *target);

/*
 * 1.5 times is no whole number of pixels: drawn straight, strokes come out one
 * and two pixels wide. So the picture is first drawn at 2, then shrunk to 0.75
 * with bilinear filtering: every stroke the same weight, edges a pixel soft.
 */
typedef struct
{
    C3D_Tex tex;
    C3D_RenderTarget *target;
    uint32_t failed;
} SharpSurface;
static SharpSurface sStageSharp;

static bool SharpMake(SharpSurface *s, int width, int height)
{
    if (s->target) return true;
    if (s->failed && sStats.frames - s->failed < 300) return false;
    if (C3D_TexInitVRAM(&s->tex, width, height, GPU_RGBA5551)
        && (s->target = C3D_RenderTargetCreateFromTex(&s->tex, GPU_TEXFACE_2D, 0, -1)))
    {
        s->failed = 0;
        return true;
    }
    if (s->tex.data) C3D_TexDelete(&s->tex);
    memset(&s->tex, 0, sizeof(s->tex));
    s->failed = sStats.frames | 1;
    return false;
}

/* The stage's surface is big: given back once no magnified stage is shown.
 * Called before a frame opens (deleting waits for the GPU by itself). */
static void SharpIdle(bool stage)
{
    if (stage || !sStageSharp.target) return;
    C3D_RenderTargetDelete(sStageSharp.target);
    C3D_TexDelete(&sStageSharp.tex);
    memset(&sStageSharp, 0, sizeof(sStageSharp));
}

/* The GBA picture in `src` (the logical surface or a plane) at 1.5 on `target`,
 * its left edge at `x`; false where there is no VRAM for it. */
static bool StageSharpBlit(C3D_Tex *src, C3D_RenderTarget *target, float x, bool blend)
{
    const float sx = CTR_STAGE_X, sy = CTR_STAGE_Y;
    const Tex3DS_SubTexture stage = {240, 160, sx / 512.0f, 1 - sy / 256.0f,
        (sx + 240) / 512.0f, 1 - (sy + 160) / 256.0f};
    const Tex3DS_SubTexture twice = {480, 320, 0, 1, 480 / 512.0f, 1 - 320 / 512.0f};

    if (!SharpMake(&sStageSharp, 512, 512)) return false;
    C2D_Flush();
    SceneOn(sStageSharp.target);
    C2D_ViewReset();
    C3D_AlphaTest(false, GPU_ALWAYS, 0);
    C3D_AlphaBlend(GPU_BLEND_ADD, GPU_BLEND_ADD, GPU_ONE, GPU_ZERO, GPU_ONE, GPU_ZERO);
    C2D_DrawImageAt((C2D_Image){src, &stage}, 0, 0, 0, NULL, 2, 2);
    C2D_Flush();
    SceneOn(target);
    C2D_ViewReset();
    BlendForget();
    if (blend) Blend(5, false, false);
    else
    {
        C3D_AlphaTest(false, GPU_ALWAYS, 0);
        C3D_AlphaBlend(GPU_BLEND_ADD, GPU_BLEND_ADD, GPU_ONE, GPU_ZERO, GPU_ONE, GPU_ZERO);
    }
    C3D_TexSetFilter(&sStageSharp.tex, GPU_LINEAR, GPU_LINEAR);
    C2D_DrawImageAt((C2D_Image){&sStageSharp.tex, &twice}, x, 0, 0, NULL, 0.75f, 0.75f);
    C2D_Flush();
    BlendForget();
    Blend(5, false, false);
    return true;
}
'''


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", type=Path, required=True)
    tree = ap.parse_args().tree.resolve()

    def edit(rel: str, *pairs: tuple[str, str]) -> None:
        path = tree / rel
        text = path.read_text(encoding="utf-8")
        for old, new in pairs:
            if text.count(old) != 1:
                raise SystemExit(f"{rel}: expected one {old.strip().splitlines()[0]!r}, found {text.count(old)}")
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8", newline="\n")

    edit("3ds_port/src/video/compose.inc",
         ("static bool WindowLightShown(void);\n", SHARP))

    # A magnified stage was always flat; one without windows can take planes.
    edit("3ds_port/src/video/present.inc",
         ("    if (sStageZoomed && !(sStageContest && f->planes)) f->stereo = f->planes = false;\n",
          "    if (sStageZoomed && !(f->planes && (sStageContest || (!sStageCovered && !(Reg(0) & 0xE000)))))\n"
          "        f->stereo = f->planes = false;\n"))
    edit("3ds_port/src/video/bands.inc",
         ("static void BlitBands(C3D_RenderTarget *target, unsigned count, float parallax)\n{\n",
          """/* A plane of a magnified stage: its GBA picture alone, as RenderEye shows it. */
static void ZoomBlit(C3D_RenderTarget *target, C3D_Tex *tex, float dx, bool blend)
{
    const float sx = CTR_STAGE_X, sy = CTR_STAGE_Y, zoom = CTR_GAME_HEIGHT / 160.0f;
    const Tex3DS_SubTexture stage = {240, 160, sx / 512.0f, 1 - sy / 256.0f,
        (sx + 240) / 512.0f, 1 - (sy + 160) / 256.0f};
    const float x = (CTR_GAME_WIDTH - 240 * zoom) / 2 + dx;

    if (StageSharpBlit(tex, target, x, blend)) return;
    C3D_TexSetFilter(tex, GPU_LINEAR, GPU_LINEAR);
    C2D_DrawImageAt((C2D_Image){tex, &stage}, x, 0, 0, NULL, zoom, zoom);
    C2D_Flush();
    C3D_TexSetFilter(tex, GPU_NEAREST, GPU_NEAREST);
}

static void BlitBands(C3D_RenderTarget *target, unsigned count, float parallax)
{
    bool zoomed = sStageZoomed && !sStageContest;

"""),
         ("    BlendForget();\n    SceneOn(target);\n    C2D_ViewReset();\n    /*\n     * The furthest plane",
          "    BlendForget();\n    if (zoomed) ColourClear(target, C2D_Color32(0, 0, 0, 255));\n"
          "    SceneOn(target);\n    C2D_ViewReset();\n    /*\n     * The furthest plane"),
         ("    else C2D_DrawImageAt((C2D_Image){&sBandTex[count - 1], &logical}, 0, 0, 0, NULL, 1, 1);\n",
          "    else if (zoomed) ZoomBlit(target, &sBandTex[count - 1], 0.0f, false);\n"
          "    else C2D_DrawImageAt((C2D_Image){&sBandTex[count - 1], &logical}, 0, 0, 0, NULL, 1, 1);\n"),
         ("            else C2D_DrawImageAt((C2D_Image){&sBandTex[band], &logical}, dx, 0, 0, NULL, 1, 1);\n",
          "            else if (zoomed) ZoomBlit(target, &sBandTex[band], dx, true);\n"
          "            else C2D_DrawImageAt((C2D_Image){&sBandTex[band], &logical}, dx, 0, 0, NULL, 1, 1);\n"))

    flat = """            C2D_ViewReset();
            Blend(5, false, false);
            SurfaceFilter(GPU_LINEAR);
            C2D_DrawImageAt((C2D_Image){&sSurface, &picture}, (CTR_GAME_WIDTH - 240 * scale) / 2,
                            (CTR_GAME_HEIGHT - (y1 - y0) * scale) / 2, 0, NULL, scale, scale);
            SurfaceFilter(GPU_NEAREST);
"""
    edit("3ds_port/src/video/bottom.inc",
         (flat, "            if (!(y0 == 0 && y1 == 160 && scale == 1.5f\n"
                "                  && StageSharpBlit(&sSurface, target, (CTR_GAME_WIDTH - 360) / 2, false)))\n"
                "            {\n" + flat + "            }\n"))
    # Before the frame opens: citro3d breaks (svcBreak) if a target is deleted inside one.
    edit("3ds_port/src/3ds_video.c",
         ("    if (!C3D_FrameBegin(C3D_FRAME_SYNCDRAW))\n",
          "    SharpIdle(sStageZoomed);\n    if (!C3D_FrameBegin(C3D_FRAME_SYNCDRAW))\n"))


if __name__ == "__main__":
    main()
