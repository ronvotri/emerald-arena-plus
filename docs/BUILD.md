# Tự build

Chạy trên Linux, hoặc Windows với [MSYS2](https://www.msys2.org) (cửa sổ **UCRT64**, không cần quyền quản trị).

**Ubuntu 24.04**
```bash
sudo apt-get install build-essential binutils-arm-none-eabi libpng-dev git python3 python3-pil libmgba-dev
```

**MSYS2 UCRT64**
```bash
pacman -S make git diffutils mingw-w64-ucrt-x86_64-{gcc,libpng,pkgconf,arm-none-eabi-binutils,python,python-pillow,mgba}
```

Rồi:
```bash
bash tools/setup_workspace.sh build/workspace
ARENA_PLUS=1 bash tools/build_vietnamese_rom.sh build/workspace
```

ROM nằm ở `build/workspace/pokeemerald.gba`. Bước đầu tải đúng phiên bản đã ghim của pokeemerald, agbcc và Emerald Arena 0.13.0. Muốn build lại sau khi sửa bản dịch thì đưa thư mục về trạng thái gốc trước: `git -C build/workspace checkout -- .`

Thêm `GAME_LANG=en` để build bản tiếng Anh không dịch.

Bỏ `ARENA_PLUS=1` nếu chỉ muốn Việt hóa, không thêm chiêu.

## Tạo bản vá

```bash
python3 tools/make_bps_patch.py create EMERALD_GOC.gba build/workspace/pokeemerald.gba ban-va.bps
```

## Kiểm thử

```bash
gcc -O2 -DUSE_PNG -o build/gba_runner tools/qa/gba_runner.c -lmgba -lpng
python3 tools/qa/verify_first_battle.py --rom build/workspace/pokeemerald.gba \
  --elf build/workspace/pokeemerald.elf --runner build/gba_runner --workdir build/qa
python3 tools/qa/verify_arena_moves.py --rom build/workspace/pokeemerald.gba \
  --elf build/workspace/pokeemerald.elf --runner build/gba_runner \
  --state build/qa/before_battle.ss --source build/workspace --workdir build/qa/moves
python3 tools/qa/verify_ball_throw.py --rom build/workspace/pokeemerald.gba \
  --elf build/workspace/pokeemerald.elf --runner build/gba_runner \
  --state build/qa/before_battle.ss --source build/workspace --workdir build/qa/ball
python3 tools/qa/verify_small_text.py --rom build/workspace/pokeemerald.gba \
  --elf build/workspace/pokeemerald.elf --runner build/gba_runner --qa build/qa --workdir build/qa/text
```

Bài đầu tự chơi từ game mới tới phòng thí nghiệm của Birch. Bài thứ hai cho cả hai bên dùng thử từng chiêu mới. Bài thứ ba thử ném trúng, ném trượt, bóng bị thoát, và gặp shiny. Bài cuối kiểm tra chữ nhỏ trong arena và bảng EXP. Với bản tiếng Anh, thêm `--language en` cho bài đầu.

## Cấu trúc

- `translations/`: bản dịch, theo nhãn trong mã nguồn.
- `tools/arena_plus/`: phần thêm chiêu và đồ cầm.
- `tools/`: font, ghép bản dịch, build và tạo bản vá.
