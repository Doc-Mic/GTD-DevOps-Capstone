"""Flask API for the GTD historical dashboard."""

import csv
import os
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from dataset import Dataset

_DEFAULT_DATASET = Path(__file__).resolve().parent.parent / 'data' / 'globalterrorismdb_0718dist.csv'
_ALLOWED_ORIGINS = ['http://localhost:4200', 'http://127.0.0.1:4200']


def _year_filter(name: str, default: int, dataset: Dataset) -> int:
    raw_year = request.args.get(name, str(default))
    if not (len(raw_year) == 4 and raw_year.isascii() and raw_year.isdecimal()):
        raise ValueError(f'{name} must be a four-digit year.')
    year = int(raw_year)
    if not dataset.year_min <= year <= dataset.year_max:
        raise ValueError(f'{name} must be between {dataset.year_min} and {dataset.year_max}.')
    return year


def create_app(dataset_path: str | Path | None = None) -> Flask:
    app = Flask(__name__)
    CORS(app, resources={r'/api/.*': {'origins': _ALLOWED_ORIGINS}})

    path = Path(dataset_path or os.environ.get('GTD_CSV_PATH') or _DEFAULT_DATASET)
    try:
        dataset = Dataset.from_csv(path, os.environ.get('GTD_CSV_ENCODING', 'cp1252'))
    except (OSError, csv.Error, ValueError, LookupError) as error:
        app.logger.warning('Could not load the GTD CSV: %s', error)
        dataset = None

    forest = None
    if dataset is not None and dataset_path is None:
        from forest import Forest
        forest = Forest(path)

    @app.errorhandler(HTTPException)
    def http_error(error: HTTPException):
        response = error.get_response()
        response.set_data(app.json.dumps({'error': error.name}))
        response.content_type = 'application/json'
        return response

    @app.get('/')
    def home():
        return jsonify(message='GTD Historical Dashboard API')

    @app.get('/api/health')
    def health():
        return jsonify(status='ok')

    @app.get('/api/hello')
    def hello():
        return jsonify(message='Hello from Flask Backend!', status='success')

    @app.get('/api/metadata')
    def metadata():
        if dataset is None:
            return jsonify(error='GTD dataset unavailable. Check the server dataset configuration.'), 503
        return jsonify(dataset.metadata())

    @app.get('/api/evaluate')
    @app.get('/api/dashboard')
    def dashboard():
        if dataset is None:
            return jsonify(error='GTD dataset unavailable. Check the server dataset configuration.'), 503
        try:
            start_year = _year_filter('startYear', dataset.year_min, dataset)
            end_year = _year_filter('endYear', dataset.year_max, dataset)
            region = request.args.get('region', '').strip() or None
            if start_year > end_year:
                raise ValueError('startYear must be less than or equal to endYear.')
            if region is not None and region not in dataset.regions:
                raise ValueError('Unknown region. See /api/metadata for valid regions.')
        except ValueError as error:
            return jsonify(error=str(error)), 400
        if request.path == '/api/evaluate':
            if forest is None:
                return jsonify(error='Classifier unavailable for this dataset.'), 503
            return jsonify(forest.evaluate(start_year, end_year, region))
        return jsonify(dataset.dashboard(start_year, end_year, region))

    return app


if __name__ == '__main__':
    create_app().run(host=os.environ.get('FLASK_HOST', '127.0.0.1'), port=5000)
