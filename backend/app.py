import os
import logging
import traceback
import threading
import time
from datetime import datetime, timedelta

from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

print("Loaded DB_USER:", os.environ.get("DB_USER"))
print("Loaded DB_PASS:", os.environ.get("DB_PASS"))

from database import init_database, create_tables
from routes import api
from datetime import datetime, timedelta

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app():
    app = Flask(__name__)
    
    CORS(app, origins=["http://localhost:3000"])
    
    init_database()
    
    create_tables()
    
    app.register_blueprint(api)
    
    @app.errorhandler(404)
    def not_found(error):
        logger.warning(f"404 error: {request.url}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Endpoint not found'
        }), 404
    
    @app.errorhandler(405)
    def method_not_allowed(error):
        logger.warning(f"405 error: {request.method} not allowed for {request.url}")
        return jsonify({
            'success': False,
            'data': None,
            'error': f'Method {request.method} not allowed for this endpoint'
        }), 405
    
    @app.errorhandler(400)
    def bad_request(error):
        logger.warning(f"400 error: {request.url} - {str(error)}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Bad request'
        }), 400
    
    @app.errorhandler(500)
    def internal_server_error(error):
        logger.error(f"500 error: {request.url} - {str(error)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Internal server error'
        }), 500
    
    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        logger.error(f"Unexpected error: {request.url} - {str(error)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'An unexpected error occurred'
        }), 500
    
    @app.before_request
    def log_request_info():
        logger.info(f"Request: {request.method} {request.url}")
        if request.is_json and request.get_json():
            logger.debug(f"Request body: {request.get_json()}")
    
    @app.after_request
    def log_response_info(response):
        logger.info(f"Response: {response.status_code} for {request.method} {request.url}")
        return response
    
    @app.route('/')
    def health_check():
        return jsonify({
            'status': 'Job Board API is running',
            'version': '1.0.0',
            'scraper_enabled': os.getenv('ENABLE_BACKGROUND_SCRAPER', 'false').lower() == 'true',
            'endpoints': {
                'jobs': {
                    'GET /api/jobs': 'Get all jobs with optional filtering and pagination',
                    'POST /api/jobs': 'Create a new job',
                    'GET /api/jobs/<id>': 'Get a specific job',
                    'PUT /api/jobs/<id>': 'Update a specific job',
                    'DELETE /api/jobs/<id>': 'Delete a specific job'
                },
                'scraper': {
                    'POST /api/scrape': 'Trigger job scraping from ActuaryList.com',
                    'GET /api/scrape/stats': 'Get scraping statistics'
                }
            }
        }), 200
    
    if os.getenv('ENABLE_BACKGROUND_SCRAPER', 'false').lower() == 'true':
        setup_background_scraper(app)
    
    return app


def setup_background_scraper(app):
    try:
        scraper_interval = int(os.getenv('SCRAPER_INTERVAL_HOURS', '24'))
        logger.info(f"Background scraper enabled (interval: {scraper_interval} hours)")
        
        def background_scraper():
            while True:
                try:
                    logger.info("Background scraper: Starting scheduled scraping")
                    
                    from scraper import scrape_jobs
                    from database import bulk_insert_jobs, get_db
                    
                    scraped_jobs = scrape_jobs(max_pages=3, headless=True)
                    
                    if scraped_jobs:
                        with app.app_context():
                            db = next(get_db())
                            stats = bulk_insert_jobs(db, scraped_jobs, check_duplicates=True)
                            logger.info(f"Background scraper: {stats['added']} jobs added, {stats['skipped']} skipped")
                    else:
                        logger.info("Background scraper: No jobs found")
                    
                except Exception as e:
                    logger.error(f"Background scraper error: {str(e)}")
                
                logger.info(f"Background scraper: Sleeping for {scraper_interval} hours")
                time.sleep(scraper_interval * 3600)

        scraper_thread = threading.Thread(target=background_scraper, daemon=True)
        scraper_thread.start()
        logger.info("Background scraper thread started")
        
    except Exception as e:
        logger.error(f"Failed to setup background scraper: {str(e)}")


def run_manual_scrape():
    try:
        print("Job Board Manual Scraper")
        print("=" * 30)
        
        app = create_app()
        
        with app.app_context():
            from scraper import scrape_jobs
            from database import bulk_insert_jobs, get_db, get_scraping_stats
            
            print("Starting scraping process...")
            
            db = next(get_db())
            initial_stats = get_scraping_stats(db)
            print(f"Jobs in database before scraping: {initial_stats['total_jobs']}")
            
            scraped_jobs = scrape_jobs(max_pages=3, headless=True)
            print(f"Scraped {len(scraped_jobs)} jobs from ActuaryList.com")
            
            if scraped_jobs:
                insert_stats = bulk_insert_jobs(db, scraped_jobs, check_duplicates=True)
                
                final_stats = get_scraping_stats(db)
                
                print(f"\nResults:")
                print(f"- Jobs added: {insert_stats['added']}")
                print(f"- Jobs skipped (duplicates): {insert_stats['skipped']}")
                print(f"- Errors: {insert_stats['errors']}")
                print(f"- Total jobs in database: {final_stats['total_jobs']}")
                
                if insert_stats['errors'] > 0:
                    print(f"\nError details (first 3):")
                    for error in insert_stats['error_details'][:3]:
                        print(f"- {error}")
                
                return insert_stats['added'] > 0
            else:
                print("No jobs were scraped.")
                return False
                
    except Exception as e:
        print(f"Manual scraping failed: {str(e)}")
        logger.error(f"Manual scraping error: {str(e)}")
        return False


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == 'scrape':
        success = run_manual_scrape()
        sys.exit(0 if success else 1)
    else:
        app = create_app()
        logger.info("Starting Job Board API server...")
        app.run(debug=True, host='0.0.0.0', port=5000)