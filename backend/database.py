from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from config import Config
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

Base = declarative_base()

engine = None
SessionLocal = None

def init_database():
    global engine, SessionLocal
    
    try:
        engine = create_engine(Config.SQLALCHEMY_DATABASE_URI)
        
        connection = engine.connect()
        connection.close()
        
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        logger.info("Database connection established successfully")
        return True
        
    except Exception as e:
        logger.error(f"Database connection failed: {str(e)}")
        logger.error("Please check your database configuration and ensure the database server is running")
        sys.exit(1)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_tables():
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Failed to create database tables: {str(e)}")
        raise

def get_jobs_with_filters(db, filters=None, sort_by='date_posted', sort_order='desc', page=1, limit=10):
    from models import Job
    
    try:
        query = db.query(Job)
        
        if filters:
            if filters.get('title'):
                query = query.filter(Job.title.ilike(f"%{filters['title']}%"))
            if filters.get('company'):
                query = query.filter(Job.company.ilike(f"%{filters['company']}%"))
            if filters.get('location'):
                query = query.filter(Job.location.ilike(f"%{filters['location']}%"))
        
        total_count = query.count()
        
        if sort_by == 'title':
            if sort_order == 'desc':
                query = query.order_by(Job.title.desc())
            else:
                query = query.order_by(Job.title.asc())
        elif sort_by == 'company':
            if sort_order == 'desc':
                query = query.order_by(Job.company.desc())
            else:
                query = query.order_by(Job.company.asc())
        elif sort_by == 'date_posted':
            if sort_order == 'desc':
                query = query.order_by(Job.date_posted.desc())
            else:
                query = query.order_by(Job.date_posted.asc())
        else:
            query = query.order_by(Job.date_posted.desc())
        
        offset = (page - 1) * limit
        jobs = query.offset(offset).limit(limit).all()
        
        total_pages = (total_count + limit - 1) // limit
        
        return {
            'jobs': jobs,
            'total_count': total_count,
            'page': page,
            'limit': limit,
            'total_pages': total_pages
        }
        
    except Exception as e:
        logger.error(f"Error in get_jobs_with_filters: {str(e)}")
        raise

def validate_query_params(sort_by, sort_order, page, limit):
    errors = []
    
    valid_sort_fields = ['date_posted', 'title', 'company']
    if sort_by and sort_by not in valid_sort_fields:
        errors.append(f"Invalid sort field. Must be one of: {', '.join(valid_sort_fields)}")
    
    valid_sort_orders = ['asc', 'desc']
    if sort_order and sort_order not in valid_sort_orders:
        errors.append(f"Invalid sort order. Must be one of: {', '.join(valid_sort_orders)}")
    
    try:
        page = int(page) if page else 1
        if page < 1:
            errors.append("Page must be a positive integer")
    except ValueError:
        errors.append("Page must be a valid integer")
    
    try:
        limit = int(limit) if limit else 10
        if limit < 1 or limit > 100:
            errors.append("Limit must be between 1 and 100")
    except ValueError:
        errors.append("Limit must be a valid integer")
    
    if errors:
        return {'valid': False, 'errors': errors}
    
    return {
        'valid': True,
        'sort_by': sort_by or 'date_posted',
        'sort_order': sort_order or 'desc',
        'page': page,
        'limit': limit
    }

def check_job_exists(db, title, company, link=None):
    from models import Job
    
    try:
        query = db.query(Job).filter(
            Job.title.ilike(title.strip()),
            Job.company.ilike(company.strip())
        )
        
        if link:
            query = query.filter(Job.link == link.strip())
        
        existing_job = query.first()
        return existing_job
        
    except Exception as e:
        logger.error(f"Error checking job existence: {str(e)}")
        return None

def bulk_insert_jobs(db, jobs_data, check_duplicates=True):
    from models import Job
    
    stats = {
        'added': 0,
        'skipped': 0,
        'errors': 0,
        'error_details': []
    }
    
    if not jobs_data:
        logger.info("No jobs data provided for bulk insert")
        return stats
    
    try:
        for job_data in jobs_data:
            try:
                if not job_data.get('title') or not job_data.get('company'):
                    stats['errors'] += 1
                    stats['error_details'].append(f"Missing required fields for job: {job_data}")
                    continue
                
                if check_duplicates:
                    existing_job = check_job_exists(
                        db, 
                        job_data['title'], 
                        job_data['company'], 
                        job_data.get('link')
                    )
                    
                    if existing_job:
                        stats['skipped'] += 1
                        logger.debug(f"Skipping duplicate job: {job_data['title']} at {job_data['company']}")
                        continue
                
                new_job = Job(
                    title=job_data['title'].strip(),
                    company=job_data['company'].strip(),
                    description=job_data.get('description', '').strip() or f"Job at {job_data['company']}",
                    location=job_data.get('location', '').strip() if job_data.get('location') else None,
                    link=job_data.get('link', '').strip() if job_data.get('link') else None,
                    date_posted=job_data.get('date_posted')
                )
                
                db.add(new_job)
                stats['added'] += 1
                
                logger.debug(f"Added job: {job_data['title']} at {job_data['company']}")
                
            except Exception as e:
                stats['errors'] += 1
                error_msg = f"Error processing job {job_data.get('title', 'Unknown')}: {str(e)}"
                stats['error_details'].append(error_msg)
                logger.error(error_msg)
                continue
        
        db.commit()
        
        logger.info(f"Bulk insert completed: {stats['added']} added, {stats['skipped']} skipped, {stats['errors']} errors")
        
    except Exception as e:
        db.rollback()
        error_msg = f"Transaction failed during bulk insert: {str(e)}"
        logger.error(error_msg)
        stats['errors'] = len(jobs_data)  # Mark all as errors
        stats['added'] = 0
        stats['skipped'] = 0
        stats['error_details'] = [error_msg]
    
    return stats

def get_scraping_stats(db):
    from models import Job
    from sqlalchemy import func
    from datetime import datetime, timedelta
    
    try:
        total_jobs = db.query(Job).count()
        
        today = datetime.now().date()
        jobs_today = db.query(Job).filter(
            func.date(Job.date_posted) == today
        ).count()
        
        week_ago = datetime.now() - timedelta(days=7)
        jobs_this_week = db.query(Job).filter(
            Job.date_posted >= week_ago
        ).count()
        
        top_companies = db.query(
            Job.company, 
            func.count(Job.id).label('job_count')
        ).group_by(Job.company).order_by(
            func.count(Job.id).desc()
        ).limit(5).all()
        
        top_locations = db.query(
            Job.location, 
            func.count(Job.id).label('job_count')
        ).filter(Job.location.isnot(None)).group_by(Job.location).order_by(
            func.count(Job.id).desc()
        ).limit(5).all()
        
        return {
            'total_jobs': total_jobs,
            'jobs_today': jobs_today,
            'jobs_this_week': jobs_this_week,
            'top_companies': [{'company': comp, 'count': count} for comp, count in top_companies],
            'top_locations': [{'location': loc, 'count': count} for loc, count in top_locations]
        }
        
    except Exception as e:
        logger.error(f"Error getting scraping stats: {str(e)}")
        return {
            'total_jobs': 0,
            'jobs_today': 0,
            'jobs_this_week': 0,
            'top_companies': [],
            'top_locations': []
        }