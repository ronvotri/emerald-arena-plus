#!/usr/bin/env python3
"""The port's OPTIONS screen (bottom screen) in Vietnamese.

The port has its own texts for that screen, picked by CTR_TEXT per language.
The Vietnamese game is built as the English one, so the English text of each is
replaced, and the bottom screen is taught the codes of the Vietnamese letters
(from the tree's charmap.txt, whose font already draws them).

usage: bottom_screen_vi.py --tree TREE
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

# Labels have no Ữ, Ỡ, Ỗ, Ễ or Ỉ: the font has those in lower case only.
TEXTS = {
    # Labels, tabs and groups
    "TEXT SPEED": "TỐC ĐỘ THOẠI",
    "BATTLE SCENE": "HIỆU ỨNG ĐÁNH",
    "BATTLE STYLE": "KIỂU ĐẤU",
    "SOUND": "ÂM THANH",
    "BUTTON MODE": "KIỂU NÚT",
    "FRAME": "KHUNG",
    "SHOW FPS": "HIỆN FPS",
    "3D ANGLE": "GÓC NHÌN 3D",
    "3D ZOOM": "PHÓNG 3D",
    "3D BLUR": "LÀM MỜ 3D",
    "3D BATTLE": "ĐẤU 3D",
    "MENU IN THE BAR": "MENU Ở THANH DƯỚI",
    "BASICS": "CƠ BẢN",
    "MENUS": "MENU",
    "SYSTEM": "MÁY",
    "CAMERA": "CAMERA",
    "PICTURE": "HÌNH ẢNH",
    "EFFECTS": "HIỆU ỨNG",
    "FIELD": "BẢN ĐỒ",
    "HELPERS": "TIỆN ÍCH",
    "CLOCK": "GIỜ",
    "RULES": "LUẬT",
    "RANDOMIZER": "XÁO TRỘN",
    "CATCHING": "BẮT",
    "PERKS": "ƯU ĐÃI",
    "ITEMS": "ĐỒ VẬT",
    "GENERAL": "CHUNG",
    "WORLD": "THẾ GIỚI",
    "GAME": "TRÒ CHƠI",
    "CHEATS": "GIAN LẬN",
    "SYNC": "ĐỒNG BỘ",
    "NEW": "MỚI",
    "SET": "ĐẶT",
    "GIVE": "NHẬN",
    "3D POKéMON: NOT ENOUGH MEMORY": "POKéMON 3D: THIẾU BỘ NHỚ",
    "USING 2D SPRITES - RESTART TO RETRY": "ĐANG DÙNG HÌNH 2D",
    "CLOSE": "ĐÓNG",
    "ACCEPT": "ĐỒNG Ý",
    "CANCEL": "HỦY",
    # Values
    "OFF": "TẮT",
    "ON": "BẬT",
    "SAVE TO KEEP": "LƯU LẠI",
    "ORIGINAL": "GỐC",
    "TIMED": "THEO GIỜ",
    "GEN VI": "ĐỜI 6",
    "BALANCED": "CHIA ĐỀU",
    "FEW": "ÍT",
    "SOME": "VỪA",
    "MANY": "NHIỀU",
    "ALL": "TẤT CẢ",
    "NORMAL": "THƯỜNG",
    "CLOUDS": "MÂY",
    "FULL": "ĐẦY ĐỦ",
    "ALWAYS": "LUÔN LUÔN",
    "FOE": "ĐỊCH",
    "YOURS": "PHE TA",
    "BOTH": "CẢ HAI",
    "LOW": "THẤP",
    "HIGH": "CAO",
    "TAP TO SET": "CHẠM ĐỂ ĐẶT",
    "POKE BALLS": "POKé BALL",
    "TMS & HMS": "TM & HM",
    "BERRIES": "TRÁI CÂY",
    "KEY ITEMS": "ĐỒ QUAN TRỌNG",
    "TAP TO GIVE": "CHẠM ĐỂ NHẬN",
    "TAP TO OPEN": "CHẠM ĐỂ MỞ",
    "BACK TO CHEATS": "QUAY LẠI",
    # Extras
    "3D STEREO": "3D NỔI",
    "3D DEPTH": "ĐỘ SÂU 3D",
    "SHADOW QUALITY": "CHẤT LƯỢNG BÓNG",
    "SPRITE FILTER": "LÀM MƯỢT HÌNH",
    "IDLE TAUNTS": "KHIÊU KHÍCH",
    "SLOW FAINT": "GỤC CHẬM",
    "SPEED EFFECTS": "HIỆU ỨNG LAO",
    "3D POKÉMON": "POKéMON 3D",
    "RANDOM BOOT SEED": "SỐ MỞ GAME",
    "SPEED": "TỐC ĐỘ",
    "REAL-TIME PACING": "NHỊP THỜI GIAN THẬT",
    "EXP FOR CATCHING": "EXP KHI BẮT",
    "PARTY EXP SHARE": "CHIA EXP CẢ ĐỘI",
    "TRADE EVO LV. 40": "TIẾN HÓA Ở LV. 40",
    "HMS WITHOUT MOVE": "HM KHÔNG CẦN HỌC",
    "VISIBLE WILD": "HIỆN THÚ HOANG",
    "WILD CHASE": "THÚ RƯỢT ĐUỔI",
    "IVS AND EVS": "IV VÀ EV",
    "REPEL PROMPT": "HỎI DÙNG REPEL",
    "INFINITE TMS": "TM VÔ HẠN",
    "RUN INDOORS": "CHẠY TRONG NHÀ",
    "REMOTE PC": "PC TỪ XA",
    "PHYS/SPEC SPLIT": "VẬT LÝ/ĐẶC BIỆT",
    "WILD ENCOUNTERS": "GẶP THÚ HOANG",
    "SHINY ODDS": "ĐỘ HIẾM SHINY",
    "ALWAYS CATCH": "BẮT CHẮC CHẮN",
    "INSTANT VICTORY": "THẮNG NGAY",
    "FAST EGGS": "NỞ TRỨNG NHANH",
    "INFINITE MONEY": "TIỀN VÔ HẠN",
    "HOENN DEX FULL": "ĐỦ DEX HOENN",
    "NATIONAL DEX ON": "MỞ DEX QUỐC GIA",
    "NATIONAL DEX FULL": "ĐỦ DEX QUỐC GIA",
    "GIVE ITEMS": "NHẬN ĐỒ",
    "POCKET": "NGĂN TÚI",
    "ITEM": "MÓN",
    "HOW MANY": "SỐ LƯỢNG",
    "DAY / NIGHT": "NGÀY / ĐÊM",
    "CLOCK SPEED": "TỐC ĐỘ GIỜ",
    "SYNC CLOCK": "LẤY GIỜ MÁY",
    "WILD POKEMON": "POKéMON HOANG",
    "SHOW CLOCK SPEED": "HIỆN TỐC ĐỘ GIỜ",
    "CLASSIC MENUS": "MENU GAME GỐC",
    "LIVE PARTY": "ĐỘI HÌNH TRỰC TIẾP",
    "LIVE BAG": "TÚI TRỰC TIẾP",
    "FOLLOWER": "POKéMON ĐI THEO",
    "ENHANCED FLYING": "BAY NÂNG CẤP",
    # Help
    "The party, bag, trainer card and Pokédex as the original game draws them, in a window on this screen. Off, this screen's own touch menus are used.":
        "Đội hình, túi, thẻ và Pokédex vẽ như game gốc, trong một khung ở màn này. Tắt thì dùng menu cảm ứng của màn dưới.",
    "The POKéMON screen shows your party without pausing the game, so you can keep walking. A Pokémon's actions open the original menu.":
        "Màn POKéMON hiện đội hình mà không dừng game, bạn vẫn đi được. Chọn hành động thì mở menu gốc.",
    "The BAG screen shows your items without pausing the game. Using an item opens the original bag.":
        "Màn TÚI hiện đồ mà không dừng game. Dùng món đồ thì mở túi gốc.",
    "How fast the whole game runs: 1x is normal, up to 4x. On a New 3DS, ZL and ZR change it too.":
        "Tốc độ cả game: 1x là bình thường, tối đa 4x. Trên New 3DS có thể đổi bằng ZL và ZR.",
    "Keeps the game and its music in real time when a frame runs late, with the sound mixed on the console's own clock. Leave it on unless the sound misbehaves.":
        "Giữ game và nhạc đúng nhịp khi máy bị chậm khung hình. Nên bật, trừ khi âm thanh bị lỗi.",
    "Starts the game's random numbers from the console's timer when it boots and on a soft reset. Off, Emerald's fixed seed is used, as on the cartridge, for RNG manipulation.":
        "Lấy số ngẫu nhiên theo đồng hồ máy khi mở game. Tắt thì dùng số cố định như băng gốc.",
    "Shows the frames per second in a corner of the screen, to see how smoothly the game runs.":
        "Hiện số khung hình mỗi giây ở góc màn để xem game chạy mượt không.",
    "Draws the overworld as a 3D voxel world instead of the original flat maps. The other options of this tab need it on.":
        "Vẽ bản đồ thành thế giới khối 3D thay cho bản đồ phẳng. Các mục khác trong thẻ này cần bật nó.",
    "The tilt of the 3D camera over the player. Change it to see more of the horizon or more from above.":
        "Độ nghiêng của camera 3D. Đổi để nhìn xa hơn về chân trời, hoặc nhìn từ trên xuống nhiều hơn.",
    "How close the 3D camera is: a higher percentage brings it nearer to the player.":
        "Camera 3D gần hay xa: số phần trăm càng cao thì càng gần nhân vật.",
    "Blurs the far part of the 3D view, like a miniature photo. The percentage is its strength.":
        "Làm mờ phần ở xa, giống ảnh mô hình. Số phần trăm là độ mạnh.",
    "The 3D slider's depth in the 3D world. AUTO: only on a New 3DS, since an older 3DS would lose speed.":
        "Hiệu ứng nổi trong thế giới 3D khi gạt thanh 3D. AUTO: chỉ bật trên New 3DS, vì máy đời cũ sẽ bị chậm.",
    "How deep the 3D effect goes with the 3D slider all the way up.":
        "Độ sâu của hiệu ứng nổi khi gạt thanh 3D lên hết cỡ.",
    "LOW: simple shadows. HIGH: shadows with the exact shape of what casts them, sharper but slower. A New 3DS starts on HIGH.":
        "THẤP: bóng đơn giản. CAO: bóng đúng hình dạng vật, nét hơn nhưng chậm hơn. New 3DS mặc định là CAO.",
    "Smooths the characters and Pokémon of the 3D world so their pixels stay even with the camera tilted. A little softer up close.":
        "Làm mượt nhân vật và Pokémon trong thế giới 3D để nét đều khi camera nghiêng. Nhìn gần hơi mềm.",
    "Battles take place over the 3D world around you instead of the original backgrounds.":
        "Trận đấu diễn ra ngay trong thế giới 3D quanh bạn thay cho nền gốc.",
    "Idle animations about every 3 seconds at the action menu, sometimes a taunt with a cry. With BOTH, the side that is ahead taunts first more often and the other answers.":
        "Khi chờ chọn lệnh, Pokémon cử động khoảng 3 giây một lần, đôi khi kêu khiêu khích. CẢ HAI: bên đang thắng thường khiêu khích trước.",
    "A fainting Pokémon's picture slows down during its last cry before it falls, as in later games. No extra movement.":
        "Pokémon sắp gục sẽ chậm lại khi kêu tiếng cuối rồi mới ngã, như các đời game sau.",
    "The zoom blur and speed lines when a 3D battle starts. The rest of the entrance stays either way.":
        "Hiệu ứng lao tới và vạch tốc độ khi vào trận 3D. Phần còn lại của màn vào trận giữ nguyên.",
    "Fly in the 3D world. CLOUDS: the camera climbs into the clouds and comes down over the new place. FULL: you also see the flight across the sky, with flying Pokémon.":
        "Bay trong thế giới 3D. MÂY: camera lên mây rồi hạ xuống nơi mới. ĐẦY ĐỦ: thấy cả chuyến bay trên trời cùng Pokémon bay.",
    "Wild Pokémon appear where you can see them in grass and water, and touching one starts the battle. MANY: they are the only encounters when walking or surfing.":
        "Pokémon hoang hiện ra trên cỏ và nước, chạm vào là đánh. NHIỀU: đi bộ hay lướt sóng chỉ gặp những con nhìn thấy.",
    "Visible wild Pokémon that notice you hop and run after you. SOME: one in three. ALL: every one.":
        "Pokémon hoang thấy bạn sẽ nhảy lên và rượt theo. VỪA: một phần ba. TẤT CẢ: con nào cũng vậy.",
    "The first Pokémon of your party walks behind you.":
        "Pokémon đầu đội hình đi theo sau bạn.",
    "Lets you run with the Running Shoes inside buildings and other places where the game normally does not.":
        "Cho chạy bằng giày chạy trong nhà và những chỗ game gốc không cho.",
    "A Pokémon that can learn an HM uses it in the field without knowing the move. You still need the HM and its badge.":
        "Pokémon học được HM thì dùng ngoài bản đồ mà không cần học. Vẫn cần có HM và huy hiệu.",
    "Tapping the name under the MAP shows this area's wild Pokémon, a page for each way to meet them. Unseen ones are ???, caught ones have a Poké Ball.":
        "Chạm tên dưới bản đồ để xem Pokémon hoang của khu này. Con chưa thấy hiện ???, con đã bắt có hình Poké Ball.",
    "Shows under the MAP how many steps your Repel has left.":
        "Hiện dưới bản đồ số bước còn lại của Repel.",
    "When a Repel wears off, asks whether to use another one of the same kind.":
        "Khi Repel hết tác dụng, hỏi có dùng thêm cái cùng loại không.",
    "Opens the PC boxes anywhere you could open the menu: press X, then R. Not during challenges such as the Elite Four or the Battle Frontier.":
        "Mở hộp PC ở bất cứ đâu mở được menu: bấm X rồi R. Không dùng được khi đấu Elite Four hay Battle Frontier.",
    "AUTO: the light outdoors follows the hour of the game's clock, with dawn, dusk and night.":
        "AUTO: ánh sáng ngoài trời theo giờ trong game, có bình minh, hoàng hôn và đêm.",
    "How fast the game's clock runs compared to real time. 24X: a whole day passes in an hour.":
        "Giờ trong game chạy nhanh cỡ nào so với thật. 24X: một ngày trôi qua trong một tiếng.",
    "Shows the game clock's speed, 1X to 120X, beside the time at the top of this screen, with or without DAY / NIGHT.":
        "Hiện tốc độ giờ game, từ 1X tới 120X, cạnh đồng hồ ở đầu màn này.",
    "TIMED: the wild Pokémon change with the time of day, and some missing from Emerald come back. ORIGINAL: the game's own lists.":
        "THEO GIỜ: Pokémon hoang đổi theo giờ, có thêm vài loài vắng mặt ở Emerald. GỐC: như game gốc.",
    "Shows a notice on the MAP when a save has no clock of its own and the 3DS clock is used instead. Tap it to hide it.":
        "Báo trên bản đồ khi file save không có đồng hồ riêng và đang dùng giờ máy 3DS. Chạm để ẩn.",
    "Sets the game's clock to the 3DS clock and its speed back to 1X. Save the game to keep it.":
        "Chỉnh giờ game theo giờ máy 3DS và đưa tốc độ về 1X. Lưu game để giữ lại.",
    "Each move is physical or special by itself, as from the fourth generation on, instead of by its type.":
        "Mỗi chiêu tự là vật lý hay đặc biệt như từ đời 4, thay vì tính theo hệ.",
    "In a Pokémon's summary, tap its stats to see its IVs and EVs.":
        "Trong trang thông tin Pokémon, chạm vào chỉ số để xem IV và EV.",
    "TMs are not used up when taught.":
        "Dạy TM xong không bị mất.",
    "Catching a wild Pokémon gives EXP as if you had defeated it.":
        "Bắt được Pokémon hoang cũng nhận EXP như đánh thắng.",
    "The whole party gets EXP from each battle. GEN VI: full EXP for those who fought, half for the rest. BALANCED: those who fought share the EXP, the rest share half.":
        "Cả đội nhận EXP sau trận. ĐỜI 6: con ra trận nhận đủ, còn lại một nửa. CHIA ĐỀU: con ra trận chia nhau, còn lại chia một nửa.",
    "Pokémon that evolve by trading evolve at level 40 instead.":
        "Pokémon phải trao đổi mới tiến hóa sẽ tiến hóa ở cấp 40.",
    "Records your Nuzlocke challenge: the first encounter of each area and the fallen Pokémon, with the next level cap. Its menu is in the bottom bar.":
        "Ghi lại thử thách Nuzlocke: Pokémon gặp đầu tiên mỗi khu, con đã gục và giới hạn cấp. Menu ở thanh dưới.",
    "Wild Pokémon are replaced by random species, chosen by the seed.":
        "Pokémon hoang thành loài ngẫu nhiên theo số gốc.",
    "The three Pokémon Professor Birch offers are random species.":
        "Ba Pokémon giáo sư Birch cho chọn là loài ngẫu nhiên.",
    "Trainers use random species, chosen by the seed.":
        "Huấn luyện viên dùng loài ngẫu nhiên theo số gốc.",
    "The number every random choice comes from: the same seed always gives the same species. Share it to play the same randomized game.":
        "Số gốc của mọi lựa chọn ngẫu nhiên: cùng số thì ra cùng loài. Chia sẻ để chơi giống nhau.",
    "Picks a new random seed.":
        "Chọn số gốc mới.",
    "How often wild Pokémon appear in grass, caves and water. OFF: none at all.":
        "Tần suất gặp Pokémon hoang trong cỏ, hang và nước. TẮT: không gặp.",
    "The chance that a wild Pokémon is shiny. The original is 1/8192.":
        "Tỉ lệ Pokémon hoang là shiny. Bản gốc là 1/8192.",
    "Every Poké Ball thrown at a wild Pokémon catches it.":
        "Ném Poké Ball nào cũng bắt được Pokémon hoang.",
    "As each turn starts an opponent faints, with EXP and money as usual. Not in link, recorded or Safari Zone battles.":
        "Đầu mỗi lượt một địch thủ gục, vẫn có EXP và tiền. Không áp dụng khi đấu nối máy, xem lại hay Safari.",
    "With an Egg in your party, one hatches every 5 steps.":
        "Có trứng trong đội thì cứ 5 bước nở một quả.",
    "Your money is always back at the most you can carry.":
        "Tiền luôn được nạp lại mức tối đa.",
    "Marks every Pokémon of the Hoenn Pokédex as seen and caught. Saving the game makes it permanent.":
        "Đánh dấu đã thấy và đã bắt mọi Pokémon trong Pokédex Hoenn. Lưu game là giữ vĩnh viễn.",
    "Unlocks the National Pokédex. Saving the game makes it permanent.":
        "Mở Pokédex Quốc Gia. Lưu game là giữ vĩnh viễn.",
    "Unlocks the National Pokédex and marks all its Pokémon as seen and caught. Saving the game makes it permanent.":
        "Mở Pokédex Quốc Gia và đánh dấu đã bắt đủ. Lưu game là giữ vĩnh viễn.",
    "The bag pocket to choose the item from.":
        "Ngăn túi để chọn món đồ.",
    "The item you will receive.":
        "Món đồ bạn sẽ nhận.",
    "How many you will receive. Key items come one at a time.":
        "Số lượng sẽ nhận. Đồ quan trọng chỉ nhận từng cái.",
    "Puts the chosen items in your bag, if there is room.":
        "Bỏ đồ đã chọn vào túi nếu còn chỗ.",
    "EXPERIMENTAL. Battle Pokémon in depth planes for the 3D slider, from the depth data this build carries. Pokémon without data keep their flat sprite.":
        "THỬ NGHIỆM. Pokémon trong trận nổi theo lớp khi gạt thanh 3D. Con chưa có dữ liệu thì vẫn hình phẳng.",
    "EXPERIMENTAL": "THỬ NGHIỆM",
    "Sprites adapted by the community: not every Pokémon has one yet. May hurt performance on Old 3DS.":
        "Hình do cộng đồng làm, chưa đủ mọi Pokémon. Máy 3DS đời cũ có thể bị chậm.",
    "You found the hidden CHEATS tab. Tap GENERAL seven times again to hide it.":
        "Bạn đã mở thẻ GIAN LẬN ẩn. Chạm CHUNG bảy lần nữa để ẩn.",
    "The CHEATS tab is hidden again. Cheats you turned on keep working.":
        "Thẻ GIAN LẬN đã ẩn. Các mục đã bật vẫn hoạt động.",
    "CANNOT BE UNDONE": "KHÔNG THỂ HOÀN TÁC",
    "This change to the Pokédex cannot be undone once you save the game. Continue?":
        "Thay đổi Pokédex này không hoàn tác được sau khi lưu game. Tiếp tục?",
}

FILES = ("3ds_bottom_options.inc", "3ds_bottom_options_help.inc", "3ds_extras.c")
STRING = r'"(?:[^"\\]|\\.)*"'
CALL = re.compile(r"(CTR_TEXT(?:_PT|_PT_DE)?\(\s*)((?:" + STRING + r"\s*)+),")
GLYPHS = "static inline uint8_t CtrLocale_Glyph(uint32_t c)\n{\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", type=Path, required=True)
    tree = ap.parse_args().tree.resolve()

    codes = {}
    for line in (tree / "charmap.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^'(.)'\s*=\s*([0-9A-F]{2})\s*(?:@.*)?$", line)
        if m and ord(m[1]) >= 0x80:
            codes.setdefault(ord(m[1]), int(m[2], 16))
    for english, text in TEXTS.items():
        missing = sorted({c for c in text if ord(c) >= 0x80 and ord(c) not in codes})
        if missing:
            raise SystemExit(f"{english!r}: the font has no {' '.join(missing)}")

    header = tree / "3ds_port/include/3ds_locale_text.h"
    source = header.read_text(encoding="utf-8")
    if source.count(GLYPHS) != 1:
        raise SystemExit("3ds_locale_text.h: CtrLocale_Glyph moved")
    cases = "".join(f"    case 0x{c:04X}: return 0x{g:02X};\n" for c, g in sorted(codes.items()))
    header.write_text(source.replace(GLYPHS, GLYPHS + "    /* Vietnamese letters, before the port's own codes. */\n"
                                     "    switch (c)\n    {\n" + cases + "    }\n"),
                      encoding="utf-8", newline="\n")

    used = set()

    def translate(m: re.Match) -> str:
        english = "".join(part[1:-1] for part in re.findall(STRING, m[2]))
        if english not in TEXTS:
            return m[0]
        used.add(english)
        return f'{m[1]}"{TEXTS[english]}",'

    for name in FILES:
        path = tree / "3ds_port/src" / name
        path.write_text(CALL.sub(translate, path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    print(f"bottom screen: {len(used)} of {len(TEXTS)} texts in Vietnamese")
    for english in TEXTS.keys() - used:
        print(f"  not found: {english!r}")


if __name__ == "__main__":
    main()
