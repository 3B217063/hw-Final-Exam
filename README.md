# 1141 期末考：動態名言佳句管理系統

## 1) 安裝套件
```bash
pip install -r requirements.txt
```

## 2) 先爬資料（前 5 頁）
```bash
python pacho.py
```

## 3) 啟動 API
```bash
uvicorn api:app --reload
```

## 4) 啟動 GUI（用 API 做 CRUD）
```bash
python gui.py
```

## 備註
- quotes.db 若不存在會自動建立
- GUI 的 API 呼叫都在背景執行緒 (threading) 中執行，避免視窗卡死
