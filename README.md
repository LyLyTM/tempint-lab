# tempint-lab — Các lớp đồ thị khoảng thời gian (temporal interval graphs)

Mô phỏng quy mô đồ chơi của bài báo **Enright, Kutner, Meeks & Yates,
"On classes of temporal interval graphs"** (arXiv:2612.29122, nộp
17/12/2026).

Đồ thị khoảng thời gian: mỗi snapshot theo thời gian là một đồ thị
khoảng (interval graph). Bài báo giới thiệu lớp mới **fixed-length**
(mỗi đỉnh giữ nguyên độ dài khoảng qua mọi snapshot, vị trí được phép
di chuyển) và chứng minh: fixed-length chứa thật sự cả hai lớp
**order-preserving** (thứ tự đầu trái của các khoảng nhất quán giữa
các snapshot) lẫn **unit** (mọi khoảng dài bằng nhau); hai lớp sau
không so sánh được với nhau; lớp **fixed-start** (đầu trái cố định)
bằng đúng order-preserving; nhận diện fixed-length là NP-complete
(quy giản từ exactly-1-in-3 SAT), trong khi độ phức tạp nhận diện
order-preserving vẫn mở. Hai bài toán **Temporal Dominating Set**
(chọn các cặp đỉnh–thời gian sao cho mọi đỉnh được phủ) và
**Non-Strict Temporal Feedback Vertex Set** đều giải được trong thời
gian đa thức trên order-preserving nhưng NP-hard ngay trên unit —
nên cũng NP-hard trên fixed-length.

## Cài đặt những gì

- **Bộ sinh instance** cho từng lớp: order-preserving, unit,
  fixed-length, interval tổng quát, và sao thời gian (underlying star
  — trường hợp Temporal Dominating Set đã NP-complete).
- **Nhận diện chính xác quy mô nhỏ**: đồ thị khoảng bằng backtracking
  thứ tự đầu mút; unit bằng điều kiện proper-interval trên hoán vị;
  order-preserving bằng tìm hoán vị thứ tự chung (điều kiện: hàng xóm
  phía sau của mỗi đỉnh tạo thành khối liên tiếp); fixed-length với
  độ dài cho trước bằng ràng buộc hiệu (difference constraints,
  Bellman–Ford) + backtracking hướng của các cặp không kề, và tìm
  kiếm trên lưới độ dài nguyên nhỏ.
- **Chứng nhân tách lớp**: claw K₁,₃ (order-preserving, không unit);
  instance unit không order-preserving; instance fixed-length không
  order-preserving cũng không unit; gadget Lemma 2 (đường P₅ + đỉnh
  gắn duy nhất vào tâm, đổi vai hai snapshot) là temporal interval
  nhưng không fixed-length.
- **Temporal Dominating Set**: oracle DP trên mặt nạ đỉnh đã phủ,
  greedy phủ tối đa, hợp các tập thống trị từng snapshot, local search
  (loại bỏ thừa + hoán đổi 2-lấy-1), leo đồi đối kháng săn khoảng
  cách greedy, và **DP trạng thái height ≤ 4 của bài báo** (dom-span,
  Lemma 10: tồn tại nghiệm tối ưu có height tối đa 4) cho instance
  order-preserving.
- **Non-Strict Temporal Feedback Vertex Set**: liệt kê chu trình đơn
  của đồ thị nền, kiểm tra tính temporal (thời gian cạnh không giảm
  dọc chu trình theo một chiều quay), oracle hitting set, greedy, và
  đối chiếu với feedback vertex set tĩnh của đồ thị nền.

## Phát hiện chính (benchmark 15 bảng, ~234 giây)

- **Tách lớp đúng như bài báo, và các lớp "hiếm" rất nhanh theo thời
  gian**: instance sinh từ unit chỉ còn order-preserving 15/40 tại
  T=2, 2/40 tại T=3 và 0/40 từ T=5 (n=7) — một thứ tự chung sống sót
  qua vài snapshot đã là sự kiện hiếm. Instance fixed-length ngẫu
  nhiên vẫn là unit 31/40 nhưng chỉ order-preserving 2/40; sao thời
  gian order-preserving 20/40 nhưng unit chỉ 1/40.
- **Lemma 2 cứng tuyệt đối**: trong 3.000 biểu diễn ngẫu nhiên của
  P₅ + đỉnh gắn vào tâm, `len(tâm) > len(đỉnh gắn)` không một lần vi
  phạm, tỉ lệ trung bình 8,47 và nhỏ nhất 1,50. Gadget đổi vai hai
  snapshot không có gán độ dài nguyên 1..4 nào khả thi (4.096 gán,
  kiểm chứng bằng ràng buộc hiệu).
- **Hai phép biến đổi của bài báo chạy nguyên văn**: độ dài mũ
  `l(v_i) = 2^{n-1-i}` (Lemma 4: order-preserving ⊆ fixed-length) khả
  thi 15/15 ở n=6, 8, 10; biểu diễn fixed-start (Lemma 7) tái tạo
  đúng mọi snapshot 15/15.
- **Nhận diện order-preserving bằng hoán vị là tường thật**: instance
  unit n=7, 8 buộc duyệt đủ 5.040 / 40.320 hoán vị (không thứ tự nào
  dùng được), trong khi nhận diện đồ thị khoảng từng snapshot chỉ
  tốn ~61–109 nút backtracking — đúng chỗ bài báo để ngỏ độ phức tạp.
- **Hợp từng snapshot là cái bẫy tệ nhất**: thống trị riêng từng
  snapshot rồi hợp lại tốn gấp 5,6–8,2 lần tối ưu (n=12, T=4), vì
  một cặp (v,t) đã phủ đỉnh v cho mọi thời gian. Greedy trên toàn bộ
  cặp đỉnh–thời gian chỉ gấp 1,03–1,10 lần, nhưng leo đồi đối kháng
  đẩy greedy lên đúng **2,00 lần** tối ưu trên cả họ unit lẫn
  fixed-length (4 so với 2); local search 2-lấy-1 chạm tối ưu 30/30
  instance unit ngẫu nhiên.
- **DP height ≤ 4 của bài báo khớp oracle tuyệt đối** (32/32 instance
  order-preserving, n tới 14, T tới 5) với số trạng thái trung bình
  4.228 (n=8,T=3) tới 48.699 (n=12,T=4) — chỉ ~1% cận thô (nT)⁴.
  Nhưng cận height 4 rất lỏng ở quy mô đồ chơi: nghiệm tối ưu có
  height tối thiểu bằng 1 trong 25/25 instance, greedy cũng chỉ cao
  tối đa 2. Dom-span có "lỗ" thật: 380/1.440 cặp có đỉnh nằm trong
  span mà không được phủ (trung bình 0,48 lỗ/cặp), đúng lý do DP phải
  nhớ cặp nào thật sự phủ đỉnh hiện tại.
- **Feedback vertex set temporal gần như không rẻ hơn tĩnh**: trên
  order-preserving hai giá trị bằng nhau tuyệt đối (3,84 so với 3,84,
  0/25 instance nhỏ hơn — đúng Lemma 18 của bài báo); ngay cả trên
  unit/fixed-length, temporal chỉ nhỏ hơn tĩnh ở 3/25 và 2/25
  instance, chênh lệch trung bình ≤ 0,12 đỉnh. Greedy hitting set
  gần tối ưu (tỉ lệ 1,000–1,027).
- **Sao thời gian**: tối ưu Temporal Dominating Set tăng vọt khi cạnh
  thưa (n=14, T=4: 3,70 tại p=0,5 lên 6,33 tại p=0,3) và giảm khi
  thêm thời gian (2,67 tại T=8); nghiệm tối ưu dùng trung bình
  1,7–2,5 cặp tại tâm — phần còn lại là các lá tự phủ khi cạnh của
  chúng vắng mặt.

## Chạy thử

```bash
PYTHONPATH=. python3 -m unittest discover -s tests   # 25 test
PYTHONPATH=. python3 benchmarks/bench_tempint.py     # 15 bảng, ~4 phút
```

Python thuần thư viện chuẩn, không phụ thuộc ngoài.

## English summary

Toy-scale simulation of Enright–Kutner–Meeks–Yates, "On classes of
temporal interval graphs" (arXiv:2612.29122): exact small-scale
recognition for temporal interval / unit / order-preserving /
fixed-length graphs (endpoint backtracking, permutation search,
difference constraints), separation witnesses for the class hierarchy,
the Lemma-2 length gadget, the exponential-length and fixed-start
constructions, a mask-DP oracle plus greedy/local-search/adversarial
heuristics for Temporal Dominating Set, the paper's height-≤4 state DP
for order-preserving instances, and temporal vs static feedback vertex
set. Highlights: order-preservation dies within a few snapshots for
unit-generated instances (0/40 by T=5), per-snapshot domination costs
5.6–8.2× the temporal optimum, adversarial search pushes greedy to
2.00× optimal, the height DP matches the oracle on 32/32 instances
with ~1% of the crude (nT)⁴ state bound, and temporal FVS is barely
cheaper than static FVS outside the order-preserving class.
