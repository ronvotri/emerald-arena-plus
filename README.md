# Emerald Arena Plus – Việt hóa

Pokémon Emerald với trận đấu **thời gian thực**: tự chạy, né và ra chiêu thay vì đánh theo lượt. Toàn bộ chữ trong game đã dịch sang **tiếng Việt có dấu**.

[English](README.en.md) · [**Chơi ngay**](https://ronvotri.github.io/emerald-arena-plus/) · [Báo lỗi](../../issues/new/choose) · [Ghi công](CREDITS.md)

![Màn tiêu đề](docs/images/title.png) ![Chiêu Double Kick trong arena](docs/images/double-kick.png)
![Thoại tiếng Việt](docs/images/mom.png) ![Chiêu Ice Beam trong arena](docs/images/ice-beam.png)

> **Bản thử nghiệm.** Đoạn đầu game đã chạy thử kỹ; phần sau cần mọi người chơi và báo lỗi.
> Đây là bản mở rộng không chính thức, dựa trên [Emerald Arena 0.13.0](https://github.com/GBurgardt/pokemon-emerald-arena) của German Burgardt. Dự án này không thuộc và không được tác giả gốc bảo trợ.

## Có gì khác bản Arena gốc

- **Tiếng Việt:** thoại, menu, túi đồ, Pokédex, thông báo trận đấu. Tên Pokémon, chiêu và vật phẩm giữ tiếng Anh.
- **266 chiêu dùng được trong arena** (bản gốc có 88): Double Kick, Bulk Up, Confusion, Earthquake, Thunderbolt, Ice Beam, Sleep Powder, Recover…
- **Ít bị đẩy về đánh theo lượt hơn:** Pokémon cầm Exp. Share, Quick Claw, đồ tăng sức mạnh theo hệ hay berry chữa trạng thái vẫn vào arena.
- **Ném mọi loại bóng ngay trong arena**, chọn từ túi rồi ngắm và ném.
- **Thấy được shiny:** 187 loài có màu shiny trong arena, kèm lấp lánh. Shiny hoang luôn còn ít nhất 1 HP nên không lỡ tay hạ gục.

![Ngắm ném Master Ball](docs/images/aim.png) ![Shiny xuất hiện trong arena](docs/images/shiny.png)

## Cách chơi

1. Chuẩn bị ROM **Pokémon Emerald (USA/Europe) gốc**, chưa vá gì. Kho này không cung cấp ROM.
   SHA-1: `f3ae088181bf583e55daf962a92bb46f4f1d07b7`
2. Mở **[trang vá](https://ronvotri.github.io/emerald-arena-plus/)**, thả ROM vào rồi bấm **Tải game về**. ROM được xử lý ngay trong trình duyệt, không gửi đi đâu.
   Muốn bản tiếng Anh không dịch thì dùng [trang này](https://ronvotri.github.io/emerald-arena-plus/en/).
3. Mở file nhận được bằng [mGBA](https://mgba.io) 0.10 trở lên.

| Nút | Trong arena |
|---|---|
| Phím hướng | Di chuyển |
| A | Đánh |
| B + hướng | Né |
| L / R | Đổi chiêu |
| Giữ L + R rồi thả | Ném bóng; phím hướng để ngắm, B để thôi |
| START | Pokémon / Túi / Chiêu / Tiếp tục |

Muốn tự vá thì tải file `.bps` ở [Releases](../../releases) và dùng [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/).

Đang chơi bản cũ? Tên game tải từ trang vá luôn giữ nguyên, nên cứ chép đè là save dùng tiếp. Từ QA11 trở về trước thì đổi tên `.sav` cho trùng một lần.

## Hỏi nhanh

**Sao vẫn có trận đánh theo lượt?** Đấu đôi luôn theo lượt. Ngoài ra còn vài đồ cầm (Leftovers, Choice Band, King's Rock, Shell Bell…) và đặc tính (Truant, Trace, Speed Boost…) chưa hỗ trợ. Thử bỏ đồ đang cầm hoặc đổi con ra trước.

**Sao có chiêu không chọn được trong arena?** Còn khoảng 88 chiêu chưa làm, chủ yếu là chiêu hỗ trợ (Roar, Taunt, Leech Seed, Sunny Day…), chiêu hạ gục một đòn, Explosion, Dive, Bounce.

**Ném trượt thì sao?** Mất quả bóng đó, còn Pokémon vẫn ở lại.

**Chiêu có y hệt bản gốc không?** Sát thương, hệ và độ chính xác theo công thức của Emerald. Vài thứ được đơn giản hóa: rối loạn chỉ làm khựng lại, chiêu đánh nhiều lần gộp thành một đòn, phản đòn không tự hạ gục mình.

**Màn hình tối khoảng 1 giây khi vào trận, mở túi hoặc đổi Pokémon?** Đó là lúc game chuyển cảnh. Lỗi đen hơn 10 giây khi ném bóng đã sửa từ QA10; nếu vẫn gặp thì bạn đang dùng bản cũ.

## Tham gia

- **Báo lỗi:** [mở một báo cáo](../../issues/new/choose), kèm ảnh chụp và nơi đang đứng.
- **Sửa câu dịch:** bản dịch nằm trong [`translations/`](translations).
- **Tự build:** xem [docs/BUILD.md](docs/BUILD.md).

## Bàn giao & tiếp tục phát triển

- [Tài liệu bàn giao cho Claude (27/12/2026): link GBA/3DS, tính năng xác nhận, tình trạng QA và yêu cầu truyền thông](docs/HANDOFF_CLAUDE_2026-12-27.md).
- **Lưu ý 3DS:** release [3ds-qa1](https://github.com/ronvotri/emerald-arena-plus/releases/tag/3ds-qa1) vẫn là bản thử nghiệm; ghi chú phát hành cho biết mới thử trên giả lập, chưa kiểm tra máy thật.
