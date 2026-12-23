# Emerald 3DS, tiếng Việt

Công cụ ghép bản dịch này vào [Emerald 3DS](https://github.com/ZallaxDev/emerald-3ds)
của Zallax và những người đóng góp (CC BY-NC-SA 4.0, phi thương mại).

Hai bản tách riêng, để người chơi tự chọn:

| Bản | Trận đấu | Thư mục trên thẻ SD | Tình trạng |
|---|---|---|---|
| Việt hóa | theo lượt, như Emerald gốc | `/3ds/emerald3ds-vn` | build được |
| Việt hóa + Arena Plus | thời gian thực | thư mục riêng khác | đang làm |

- `build_3ds.sh`: dựng bản Việt hóa từ bản sao mã nguồn Emerald 3DS.
- `apply_vietnamese.py`: ghép bản dịch và bộ chữ.
- `new_texts.vi.json`: câu chỉ có ở bản 3DS.
- `merge_arena.py`: ghép mã Arena. Chưa build xong, chưa dùng trong `build_3ds.sh`.

File `.3dsx` dựng ra có chứa dữ liệu game: không đăng lên mạng, không đưa vào kho.
