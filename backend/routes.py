from flask import Blueprint, request, jsonify
from sqlalchemy.orm import Session
from database import get_db, get_jobs_with_filters, validate_query_params
from models import Job
import logging

logger = logging.getLogger(__name__)

api = Blueprint('api', __name__, url_prefix='/api')

def validate_job_data(data, required_fields=None):
    if required_fields is None:
        required_fields = ['title', 'company']
    
    if not data:
        return ["No data provided"]
    
    errors = []
    
    for field in required_fields:
        if field not in data or not data[field] or not str(data[field]).strip():
            errors.append(f"{field} is required")
    
    if 'title' in data and data['title'] and len(str(data['title']).strip()) > 200:
        errors.append("Title must be 200 characters or less")
    
    if 'company' in data and data['company'] and len(str(data['company']).strip()) > 200:
        errors.append("Company must be 200 characters or less")
    
    if 'location' in data and data['location'] and len(str(data['location']).strip()) > 200:
        errors.append("Location must be 200 characters or less")
    
    if 'link' in data and data['link'] and len(str(data['link']).strip()) > 500:
        errors.append("Link must be 500 characters or less")
    
    return errors

@api.route('/jobs', methods=['GET'])
def get_jobs():
    try:
        title_filter = request.args.get('title')
        company_filter = request.args.get('company')
        location_filter = request.args.get('location')
        sort_by = request.args.get('sort_by')
        sort_order = request.args.get('sort_order')
        page = request.args.get('page')
        limit = request.args.get('limit')
        
        validation_result = validate_query_params(sort_by, sort_order, page, limit)
        if not validation_result['valid']:
            logger.warning(f"Invalid query parameters: {validation_result['errors']}")
            return jsonify({
                'success': False,
                'data': None,
                'error': f"Invalid parameters: {', '.join(validation_result['errors'])}"
            }), 400
        
        filters = {}
        if title_filter:
            filters['title'] = title_filter
        if company_filter:
            filters['company'] = company_filter
        if location_filter:
            filters['location'] = location_filter
        
        db = next(get_db())
        
        result = get_jobs_with_filters(
            db=db,
            filters=filters if filters else None,
            sort_by=validation_result['sort_by'],
            sort_order=validation_result['sort_order'],
            page=validation_result['page'],
            limit=validation_result['limit']
        )
        
        logger.info(f"Retrieved {len(result['jobs'])} jobs (page {result['page']}/{result['total_pages']})")
        
        return jsonify({
            'success': True,
            'data': {
                'jobs': [job.to_dict() for job in result['jobs']],
                'pagination': {
                    'total_count': result['total_count'],
                    'page': result['page'],
                    'limit': result['limit'],
                    'total_pages': result['total_pages']
                }
            },
            'error': None
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching jobs: {str(e)}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Internal server error'
        }), 500

@api.route('/jobs/<int:job_id>', methods=['GET'])
def get_job(job_id):
    try:
        if job_id <= 0:
            logger.warning(f"Invalid job ID provided: {job_id}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Invalid job ID'
            }), 400
        
        db = next(get_db())
        job = db.query(Job).filter(Job.id == job_id).first()
        
        if not job:
            logger.warning(f"Job not found: {job_id}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Job not found'
            }), 404
        
        logger.info(f"Retrieved job: {job_id}")
        
        return jsonify({
            'success': True,
            'data': job.to_dict(),
            'error': None
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching job {job_id}: {str(e)}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Internal server error'
        }), 500

@api.route('/jobs', methods=['POST'])
def create_job():
    try:
        if not request.is_json:
            logger.warning("Invalid content type for job creation")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Content-Type must be application/json'
            }), 400
        
        data = request.get_json()
        
        if not data:
            logger.warning("Empty request body for job creation")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Request body cannot be empty'
            }), 400
        
        errors = validate_job_data(data, required_fields=['title', 'company', 'description'])
        if errors:
            logger.warning(f"Validation errors for job creation: {errors}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Validation failed',
                'details': errors
            }), 400
        
        db = next(get_db())
        
        existing_job = db.query(Job).filter(
            Job.title.ilike(data['title'].strip()),
            Job.company.ilike(data['company'].strip())
        ).first()
        
        if existing_job:
            logger.warning(f"Duplicate job attempt: {data['title']} at {data['company']}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'A job with this title at this company already exists'
            }), 409
        
        new_job = Job(
            title=data['title'].strip(),
            company=data['company'].strip(),
            description=data['description'].strip(),
            location=data.get('location', '').strip() if data.get('location') else None,
            link=data.get('link', '').strip() if data.get('link') else None
        )
        
        db.add(new_job)
        db.commit()
        db.refresh(new_job)
        
        logger.info(f"Created new job: {new_job.title} at {new_job.company}")
        
        return jsonify({
            'success': True,
            'data': new_job.to_dict(),
            'error': None
        }), 201
        
    except Exception as e:
        logger.error(f"Error creating job: {str(e)}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Internal server error'
        }), 500

@api.route('/jobs/<int:job_id>', methods=['PUT'])
def update_job(job_id):
    try:
        if job_id <= 0:
            logger.warning(f"Invalid job ID provided: {job_id}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Invalid job ID'
            }), 400
        
        if not request.is_json:
            logger.warning("Invalid content type for job update")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Content-Type must be application/json'
            }), 400
        
        data = request.get_json()
        
        if not data:
            logger.warning(f"Empty request body for job update: {job_id}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Request body cannot be empty'
            }), 400
        
        db = next(get_db())
        job = db.query(Job).filter(Job.id == job_id).first()
        
        if not job:
            logger.warning(f"Job not found for update: {job_id}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Job not found'
            }), 404
        
        fields_to_validate = []
        for field in ['title', 'company', 'description']:
            if field in data:
                fields_to_validate.append(field)
        
        errors = validate_job_data(data, required_fields=[])
        if errors:
            logger.warning(f"Validation errors for job update {job_id}: {errors}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Validation failed',
                'details': errors
            }), 400
        
        if 'title' in data or 'company' in data:
            new_title = data.get('title', job.title).strip()
            new_company = data.get('company', job.company).strip()
            
            existing_job = db.query(Job).filter(
                Job.title.ilike(new_title),
                Job.company.ilike(new_company),
                Job.id != job_id  # Exclude current job
            ).first()
            
            if existing_job:
                logger.warning(f"Duplicate job attempt during update: {new_title} at {new_company}")
                return jsonify({
                    'success': False,
                    'data': None,
                    'error': 'A job with this title at this company already exists'
                }), 409
        
        updated_fields = []
        
        if 'title' in data and data['title'].strip() != job.title:
            job.title = data['title'].strip()
            updated_fields.append('title')
        if 'company' in data and data['company'].strip() != job.company:
            job.company = data['company'].strip()
            updated_fields.append('company')
        if 'description' in data and data['description'].strip() != job.description:
            job.description = data['description'].strip()
            updated_fields.append('description')
        if 'location' in data:
            new_location = data['location'].strip() if data['location'] else None
            if new_location != job.location:
                job.location = new_location
                updated_fields.append('location')
        if 'link' in data:
            new_link = data['link'].strip() if data['link'] else None
            if new_link != job.link:
                job.link = new_link
                updated_fields.append('link')
        
        if not updated_fields:
            logger.info(f"No changes detected for job {job_id}")
            return jsonify({
                'success': True,
                'data': job.to_dict(),
                'error': None,
                'message': 'No changes detected'
            }), 200
        
        db.commit()
        db.refresh(job)
        
        logger.info(f"Updated job {job_id}, fields: {', '.join(updated_fields)}")
        
        return jsonify({
            'success': True,
            'data': job.to_dict(),
            'error': None,
            'updated_fields': updated_fields
        }), 200
        
    except Exception as e:
        logger.error(f"Error updating job {job_id}: {str(e)}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Internal server error'
        }), 500

@api.route('/jobs/<int:job_id>', methods=['DELETE'])
def delete_job(job_id):
    try:
        if job_id <= 0:
            logger.warning(f"Invalid job ID provided for deletion: {job_id}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Invalid job ID'
            }), 400
        
        db = next(get_db())
        job = db.query(Job).filter(Job.id == job_id).first()
        
        if not job:
            logger.warning(f"Job not found for deletion: {job_id}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Job not found'
            }), 404
        
        job_title = job.title
        job_company = job.company
        
        db.delete(job)
        db.commit()
        
        logger.info(f"Deleted job {job_id}: {job_title} at {job_company}")
        
        return jsonify({
            'success': True,
            'data': {
                'message': f'Job "{job_title}" at "{job_company}" has been deleted',
                'deleted_id': job_id
            },
            'error': None
        }), 200
        
    except Exception as e:
        logger.error(f"Error deleting job {job_id}: {str(e)}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Internal server error'
        }), 500

@api.route('/scrape', methods=['POST'])
def scrape_jobs():
    """Trigger job scraping from ActuaryList.com and save to database"""
    try:
        data = request.get_json() if request.is_json else {}
        max_pages = data.get('max_pages', 3) if data else 3
        check_duplicates = data.get('check_duplicates', True) if data else True
        
        try:
            max_pages = int(max_pages)
            if max_pages < 1 or max_pages > 10:
                return jsonify({
                    'success': False,
                    'data': None,
                    'error': 'max_pages must be between 1 and 10'
                }), 400
        except (ValueError, TypeError):
            return jsonify({
                'success': False,
                'data': None,
                'error': 'max_pages must be a valid integer'
            }), 400
        
        logger.info(f"Starting job scraping with max_pages={max_pages}, check_duplicates={check_duplicates}")
        
        try:
            from scraper import scrape_jobs as scraper_function
        except ImportError as e:
            logger.error(f"Failed to import scraper: {str(e)}")
            return jsonify({
                'success': False,
                'data': None,
                'error': 'Scraper module not available. Ensure selenium dependencies are installed.'
            }), 500
        
        try:
            scraped_jobs = scraper_function(max_pages=max_pages, headless=True)
            logger.info(f"Scraper returned {len(scraped_jobs)} jobs")
            
            if not scraped_jobs:
                return jsonify({
                    'success': True,
                    'data': {
                        'message': 'Scraping completed but no jobs were found',
                        'scraped': 0,
                        'added': 0,
                        'skipped': 0,
                        'errors': 0
                    },
                    'error': None
                }), 200
            
        except Exception as e:
            logger.error(f"Scraping failed: {str(e)}")
            return jsonify({
                'success': False,
                'data': None,
                'error': f'Scraping failed: {str(e)}'
            }), 500
        
        try:
            from database import bulk_insert_jobs, get_scraping_stats
            
            db = next(get_db())
            
            stats_before = get_scraping_stats(db)
            
            insert_stats = bulk_insert_jobs(db, scraped_jobs, check_duplicates=check_duplicates)
            
            stats_after = get_scraping_stats(db)
            
            logger.info(f"Database insertion completed: {insert_stats}")
            
            response_data = {
                'success': True,
                'data': {
                    'message': f'Scraping completed successfully',
                    'scraping': {
                        'scraped': len(scraped_jobs),
                        'added': insert_stats['added'],
                        'skipped': insert_stats['skipped'],
                        'errors': insert_stats['errors']
                    },
                    'database_stats': {
                        'total_jobs_before': stats_before['total_jobs'],
                        'total_jobs_after': stats_after['total_jobs'],
                        'jobs_added_today': stats_after['jobs_today']
                    }
                },
                'error': None
            }
            
            if insert_stats['errors'] > 0:
                response_data['data']['error_details'] = insert_stats['error_details'][:5]  # Limit error details
            
            if insert_stats['errors'] > 0 and insert_stats['added'] == 0:
                response_data['success'] = False
                response_data['error'] = 'All scraped jobs failed to insert into database'
                return jsonify(response_data), 500
            elif insert_stats['errors'] > 0:
                return jsonify(response_data), 207  # Multi-status
            else:
                return jsonify(response_data), 200
                
        except Exception as e:
            logger.error(f"Database insertion failed: {str(e)}")
            return jsonify({
                'success': False,
                'data': None,
                'error': f'Failed to save jobs to database: {str(e)}'
            }), 500
        
    except Exception as e:
        logger.error(f"Unexpected error in scrape endpoint: {str(e)}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Internal server error'
        }), 500

@api.route('/scrape/stats', methods=['GET'])
def get_scrape_stats():
    """Get scraping and database statistics"""
    try:
        from database import get_scraping_stats
        
        db = next(get_db())
        stats = get_scraping_stats(db)
        
        return jsonify({
            'success': True,
            'data': stats,
            'error': None
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting scrape stats: {str(e)}")
        return jsonify({
            'success': False,
            'data': None,
            'error': 'Internal server error'
        }), 500
