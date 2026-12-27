# Bàn giao Claude: Emerald Arena Plus (27/12/2026)

## Phạm vi và nguồn
Repo: https://github.com/ronvotri/emerald-arena-plus (`main`). Đây là dự án cộng đồng phi lợi nhuận, không chính thức. Đối chiếu README.md, README.en.md, CHANGELOG.md, docs/BUILD.md và release `3ds-qa1` trước khi thay đổi. Không tự nhận công upstream; xem CREDITS.md.

## Link cần bảo toàn
- **GBA Emerald Arena Plus – Việt hóa, trình vá ROM gốc tại trình duyệt:** https://ronvotri.github.io/emerald-arena-plus/
- GBA Arena Plus tiếng Anh: https://ronvotri.github.io/emerald-arena-plus/en/
- Releases/patch BPS: https://github.com/ronvotri/emerald-arena-plus/releases
- **Emerald 3DS – đánh theo lượt:** https://ronvotri.github.io/emerald-arena-plus/3ds/
- **Emerald Arena Plus 3DS – thời gian thực:** https://ronvotri.github.io/emerald-arena-plus/3ds-arena/
- Release 3DS QA1 ngày 24/12/2026: https://github.com/ronvotri/emerald-arena-plus/releases/tag/3ds-qa1
- Upstream Arena 0.13.0, German Burgardt: https://github.com/GBurgardt/pokemon-emerald-arena
- Emerald 3DS 0.6.1 upstream: ZallaxDev (xem giấy phép và ghi công trong repo).

## Phân biệt các bản
**GBA Arena Plus:** Pokémon Emerald với trận đấu thời gian thực (di chuyển/né/ra chiêu). Việt hóa thoại, menu, túi đồ, Pokédex, thông báo; tên Pokémon, chiêu và item giữ tiếng Anh. 266 chiêu dùng trong arena (tăng từ 88), hỗ trợ thêm đồ cầm như Exp. Share, Quick Claw, đồ tăng hệ, berry; ném mọi loại bóng trực tiếp trong arena, bóng trượt bị mất; 187 loài shiny hiện màu riêng, hiệu ứng lấp lánh, shiny hoang trong arena giữ ít nhất 1 HP. Đấu đôi và một số tương tác chưa tương thích vẫn theo lượt. Changelog QA9–QA12 ghi các sửa lỗi màn hình đen và font chữ nhỏ. README vẫn gọi là **thử nghiệm, mới kiểm tra kỹ phần đầu cốt truyện**.

**3DS QA1:** Hai game riêng: Emerald 3DS *đánh theo lượt*, Arena Plus 3DS *đánh thời gian thực*. Trang builder chọn VI/EN, nhập ROM gốc và tải ZIP để chép ra gốc SD; đổi ngôn ngữ vẫn giữ save theo release. Cần 3DS/2DS có Luma3DS và Homebrew Launcher. **Release ghi mới thử trên giả lập, CHƯA kiểm thử trên máy 3DS thật**; vài nhãn màn hình dưới còn tiếng Anh. Các ZIP assets bên dưới release dành cho trang builder, không phải file người dùng tải trực tiếp. Tính năng hiển thị voxel/3D không kính của nhánh Emerald 3DS cần kiểm tra phạm vi và máy thật trước khi tuyên bố chung cho cả hai game. 2DS không có màn 3D nổi.

**ROM và bản quyền:** Repo không cung cấp ROM Pokémon Emerald thương mại. Người chơi dùng ROM Emerald (USA/Europe) gốc chưa vá (SHA-1 trong README: `f3ae088181bf583e55daf962a92bb46f4f1d07b7`). Builder xử lý ROM trong trình duyệt người chơi. Không thêm ROM vào repo hay release.

## Việc Claude tiếp tục
1. Pull repo, đọc tài liệu trên, kiểm tra commit/release mới sau 27/12/2026; đừng coi tài liệu này là trạng thái bất biến.
2. Tách rõ GBA BPS, 3DS turn-based, 3DS arena realtime trên website/README. Giữ đường dẫn chính xác.
3. QA build GBA theo docs/BUILD.md: first battle, 266 moves, Poké Ball, shiny, text layout; kiểm tra lỗi từng được fix ở QA10–QA12 và hồi quy save.
4. QA máy thật Old/New 3DS và 2DS nếu có: thao tác nút/cảm ứng, màn hình dưới, tiếng Việt, hiệu năng, save, chuyển ngôn ngữ, hiệu ứng 3D chỉ trên 3DS có hỗ trợ. Không quảng cáo đã hoàn tất trước khi QA.
5. Bảo toàn credits, license upstream; không ghi đè save hoặc đưa ROM bản quyền lên repo.

## Yêu cầu bài đăng Votri Valley từ cuộc trao đổi
- Muốn **Fanpage và Discord tiếng Việt**, giọng “tui”, hoài niệm GBA/Hoenn, vui vừa phải, ít emoji.
- Bài phải nêu **hai bản** Emerald 3DS (phiêu lưu/đấu theo lượt) và Emerald Arena Plus (realtime), không nhập nhằng. Arena Plus còn có **bản GBA** tạo từ ROM gốc, với 266 chiêu, ném bóng, shiny, đồ cầm và Việt hóa.
- Nhấn mạnh khả năng chơi trên Nintendo 3DS và **3D không kính có điều kiện**; không khẳng định 2DS có stereoscopic 3D hoặc mọi bản đều đã xác nhận trên máy thật.
- User cần **link phiên bản GBA**: đưa link builder https://ronvotri.github.io/emerald-arena-plus/ chứ không cung cấp ROM gốc.
- Không khẳng định đã QA đủ, ổn định tuyệt đối, hay “đã phát hành chính thức”.

Đây là bàn giao nội dung/tiến độ dựa trên tài liệu repo, **không phải bản sửa mã nguồn hoặc chứng nhận QA**.
