# 📱 Phân Loại Số Đẹp + Phong Thủy + Sim Kinh Dịch

Tool phân loại số điện thoại theo 3 tiêu chí:
- **Số đẹp**: Tam hoa, Tứ quý, Ngũ quý, Lục quý, Taxi, Gánh, Tiến, Lùi, 3 phím, Ngày sinh
- **Phong Thủy KTC**: Bát Cực Linh Số + Cấp số nhân (số 5) + Hung liền kề + Đuôi hung
- **Sim Kinh Dịch**: Bói 4/6 số cuối theo bảng 80 quẻ

## Deploy lên Streamlit Cloud
1. Push repo này lên GitHub (chỉ cần 3 file: `app.py`, `requirements.txt`, `README.md`)
2. Vào [share.streamlit.io](https://share.streamlit.io)
3. Chọn repo → Main file: `app.py` → Deploy

## Chạy local
```bash
pip install streamlit openpyxl
streamlit run app.py
```
