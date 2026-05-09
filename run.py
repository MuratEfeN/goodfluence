from app import create_app

app = create_app()

if __name__ == '__main__':
    # Debug modu geliştirme aşamasında True olmalı
    app.run(debug=True)