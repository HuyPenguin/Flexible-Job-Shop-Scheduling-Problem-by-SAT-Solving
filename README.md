Giải bài toán Flexible Job Shop Scheduling bằng phương pháp Incremental SAT.
Đây là bài tập lớn môn Các vấn đề hiện đại trong KHMT.

Nhóm sinh viên:
- Nguyễn Quốc Huy
- Nguyễn Tuấn Thảo
- Nguyễn Trung Kiên

## Chạy solver SAT

Cài thư viện: `python -m pip install python-sat`.

Từ thư mục gốc dự án:

```powershell
python src/main.py fjsp-instances\kacem\k1.json
python src/main.py fjsp-instances\kacem\k1.json --time-limit 60 --output result.json
```

Mặc định solver chạy không giới hạn thời gian. Truyền `--time-limit` để giới hạn tổng thời gian các lần gọi SAT cho một instance.
Thời gian mã hóa và giải mã nằm ngoài giới hạn này.

## Chạy solver CP và MIP

Các solver đối chứng nằm trong `src/solvers/cp` và `src/solvers/mip`, dùng chung
đầu vào FJSP và định dạng kết quả với SAT:

```powershell
python src/main.py fjsp-instances\kacem\k1.json --solver cp --time-limit 60
python src/main.py fjsp-instances\kacem\k1.json --solver mip --time-limit 60
```

CP dùng IBM ILOG CP Optimizer qua DOcplex CP; MIP dùng CPLEX qua DOcplex MP.
Cần cài `docplex`, các API/binary solver tương ứng và license hợp lệ; cài
`docplex` một mình không cung cấp CP Optimizer hoặc CPLEX.

## Chạy solver CP-SAT

CP-SAT dùng OR-Tools, không yêu cầu license thương mại:

```powershell
python -m pip install ortools
python src/main.py fjsp-instances\kacem\k1.json --solver cp-sat --time-limit 60
```

## Chạy benchmark

```powershell
python src/benchmark.py --solvers sat --datasets kacem --time-limit 60 --output benchmark.csv
```

Cột `optimal` so sánh `best_makespan` với dữ liệu trong `fjsp-instances/instances.json`:

| Dữ liệu tham chiếu | Kết quả | `optimal` |
| --- | --- | --- |
| Có `optimum` | `best_makespan == optimum` | `true` |
| Có `optimum` | `best_makespan > optimum` | `false` |
| Có `optimum` | `best_makespan < optimum` | `new` |
| `optimum = null`, có bounds | `best_makespan < UB` | `new` |
| `optimum = null`, có bounds | `best_makespan == UB` | `matched` |
| `optimum = null`, có bounds | `best_makespan > UB` | `no ans` |
| Bất kỳ | `best_makespan = null` hoặc solver gặp lỗi | `no ans` |

`UB` là `bounds.upper`; `matched` nghĩa là đạt UB đã biết, chưa khẳng định tối ưu.
Giữ nguyên `best_makespan` do solver trả về, kể cả khi vượt UB.

## Sinh biểu đồ so sánh

Cài Matplotlib và chạy từ thư mục gốc dự án:

```powershell
python -m pip install matplotlib
python generate_figures.py
```

Script đọc các CSV trong `results/` và sinh 5 biểu đồ ở cả định dạng PNG và
PDF trong `results/figures/`. Có thể đổi thư mục dữ liệu hoặc nơi lưu bằng
`--results-dir` và `--output-dir`.
