# S.A.M.（Stand Alone Mission）体験

攻殻機動隊風のスロット体験デモ（Streamlit）。

## ローカルで動かす

```bash
cd sam-game
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

ブラウザで http://localhost:8501 を開く。

## 無料でインターネット公開（Streamlit Community Cloud）

1. この **sam-game** フォルダだけを GitHub の新しいリポジトリに上げる
2. https://share.streamlit.io で GitHub ログイン → **New app**
3. **Main file path** に `app.py` を指定して Deploy

更新するときはコードを直して `git push` するだけ（自動で再公開される）。
