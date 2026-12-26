# backend/app.py
from os import getenv
from web import create_app

env = getenv('FLASK_ENV', 'production')
app = create_app(env)

if __name__ == "__main__":
    dev = env == 'development'
    app.run(host='127.0.0.1' if dev else '0.0.0.0', debug=dev, port=int(getenv("PORT", 8080)))