from os import getenv
from web import create_app

app = create_app('development')  # Set to 'production' if needed
# app = create_app('production')  # Set to 'production' if needed

# print(app.config)
from flask import jsonify
@app.route("/routes")
def site_map():
    links = []
    # for rule in app.url_map.iter_rules():
    for rule in app.url_map._rules:
        print(rule.rule)
        """ Filter out rules we can't navigate to in a browser, and rules that require parameters """
        links.append({'url': rule.rule, 'view': rule.endpoint})
    return jsonify(links), 200

if __name__ == "__main__":
    # app.run(host='0.0.0.0', port=int(getenv("PORT", 8080)))
    app.run(host='0.0.0.0', debug=True, port=int(getenv("PORT", 8080)))
    
