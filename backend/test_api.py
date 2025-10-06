#!/usr/bin/env python3

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:5000/api"
HEADERS = {'Content-Type': 'application/json'}

def print_test_header(test_name):
    print(f"\n{'='*60}")
    print(f"Testing: {test_name}")
    print(f"{'='*60}")

def print_response(response, expected_status=None):
    print(f"Status Code: {response.status_code}")
    try:
        response_data = response.json()
        print(f"Response: {json.dumps(response_data, indent=2)}")
    except:
        print(f"Response Text: {response.text}")
    
    if expected_status and response.status_code != expected_status:
        print(f"⚠️  Expected status {expected_status}, got {response.status_code}")
    elif expected_status and response.status_code == expected_status:
        print(f"✅ Status code matches expected {expected_status}")
    print("-" * 40)

def test_health_check():
    print_test_header("Health Check")
    response = requests.get("http://localhost:5000/")
    print_response(response, 200)

def test_create_jobs():
    print_test_header("Job Creation Tests")
    
    print("1. Creating valid job...")
    job_data = {
        "title": "Senior Python Developer",
        "company": "Tech Corp",
        "description": "Develop and maintain Python applications",
        "location": "San Francisco, CA"
    }
    response = requests.post(f"{BASE_URL}/jobs", json=job_data, headers=HEADERS)
    print_response(response, 201)
    created_job_id = None
    if response.status_code == 201:
        created_job_id = response.json().get('data', {}).get('id')
        print(f"Created job ID: {created_job_id}")
    
    print("2. Creating job with minimal data...")
    minimal_job = {
        "title": "Data Analyst",
        "company": "Analytics Inc",
        "description": "Analyze data and create reports"
    }
    response = requests.post(f"{BASE_URL}/jobs", json=minimal_job, headers=HEADERS)
    print_response(response, 201)
    
    print("3. Creating job with missing required field...")
    invalid_job = {
        "title": "Marketing Manager",
        "description": "Lead marketing campaigns"
    }
    response = requests.post(f"{BASE_URL}/jobs", json=invalid_job, headers=HEADERS)
    print_response(response, 400)
    
    print("4. Creating duplicate job...")
    response = requests.post(f"{BASE_URL}/jobs", json=job_data, headers=HEADERS)
    print_response(response, 409)
    
    print("5. Creating job with invalid content type...")
    response = requests.post(f"{BASE_URL}/jobs", data="invalid", headers={'Content-Type': 'text/plain'})
    print_response(response, 400)
    
    return created_job_id

def test_get_jobs():
    print_test_header("Get Jobs Tests")
    
    print("1. Get all jobs...")
    response = requests.get(f"{BASE_URL}/jobs")
    print_response(response, 200)
    
    print("2. Get jobs with pagination...")
    response = requests.get(f"{BASE_URL}/jobs?page=1&limit=5")
    print_response(response, 200)
    
    print("3. Get jobs with title filter...")
    response = requests.get(f"{BASE_URL}/jobs?title=Python")
    print_response(response, 200)
    
    print("4. Get jobs with company filter...")
    response = requests.get(f"{BASE_URL}/jobs?company=Tech")
    print_response(response, 200)
    
    print("5. Get jobs with sorting...")
    response = requests.get(f"{BASE_URL}/jobs?sort_by=title&sort_order=asc")
    print_response(response, 200)
    
    print("6. Get jobs with invalid sorting parameter...")
    response = requests.get(f"{BASE_URL}/jobs?sort_by=invalid_field")
    print_response(response, 400)

def test_get_single_job(job_id):
    print_test_header("Get Single Job Tests")
    
    if job_id:
        print(f"1. Get job by valid ID ({job_id})...")
        response = requests.get(f"{BASE_URL}/jobs/{job_id}")
        print_response(response, 200)
    
    print("2. Get job by invalid ID...")
    response = requests.get(f"{BASE_URL}/jobs/999999")
    print_response(response, 404)
    
    print("3. Get job with invalid ID format...")
    response = requests.get(f"{BASE_URL}/jobs/abc")
    print_response(response, 404)

def test_update_jobs(job_id):
    print_test_header("Job Update Tests")
    
    if job_id:
        print(f"1. Update job with valid data ({job_id})...")
        update_data = {
            "title": "Senior Python Developer - Updated",
            "location": "Remote"
        }
        response = requests.put(f"{BASE_URL}/jobs/{job_id}", json=update_data, headers=HEADERS)
        print_response(response, 200)
        
        print(f"2. Update job with all fields ({job_id})...")
        full_update = {
            "title": "Lead Python Developer",
            "company": "Tech Corp Updated",
            "description": "Lead Python development team and architecture decisions",
            "location": "New York, NY"
        }
        response = requests.put(f"{BASE_URL}/jobs/{job_id}", json=full_update, headers=HEADERS)
        print_response(response, 200)
    
    print("3. Update non-existent job...")
    update_data = {"title": "Updated Title"}
    response = requests.put(f"{BASE_URL}/jobs/999999", json=update_data, headers=HEADERS)
    print_response(response, 404)
    
    print("4. Update job with invalid content type...")
    response = requests.put(f"{BASE_URL}/jobs/1", data="invalid", headers={'Content-Type': 'text/plain'})
    print_response(response, 400)
    
    print("5. Update job with empty data...")
    response = requests.put(f"{BASE_URL}/jobs/1", json={}, headers=HEADERS)
    print_response(response, 400)

def test_delete_jobs(job_id):
    print_test_header("Job Deletion Tests")
    
    print("1. Delete non-existent job...")
    response = requests.delete(f"{BASE_URL}/jobs/999999")
    print_response(response, 404)
    
    print("2. Delete job with invalid ID...")
    response = requests.delete(f"{BASE_URL}/jobs/abc")
    print_response(response, 404)
    
    if job_id:
        print(f"3. Delete valid job ({job_id})...")
        response = requests.delete(f"{BASE_URL}/jobs/{job_id}")
        print_response(response, 200)
        
        print(f"4. Try to get deleted job ({job_id})...")
        response = requests.get(f"{BASE_URL}/jobs/{job_id}")
        print_response(response, 404)

def test_scraping_endpoints():
    print_test_header("Scraping Endpoints Tests")
    
    print("1. Get scraping stats...")
    response = requests.get(f"{BASE_URL}/scrape/stats")
    print_response(response, 200)
    
    print("2. Trigger scraping (this may take a while)...")
    print("⚠️  This test may take 30+ seconds to complete...")
    try:
        response = requests.post(f"{BASE_URL}/scrape", timeout=60)
        print_response(response, 200)
    except requests.exceptions.Timeout:
        print("⚠️  Scraping request timed out (this is normal)")
    except Exception as e:
        print(f"⚠️  Scraping request failed: {str(e)}")

def test_error_scenarios():
    print_test_header("Error Handling Tests")
    
    print("1. Request to non-existent endpoint...")
    response = requests.get(f"{BASE_URL}/nonexistent")
    print_response(response, 404)
    
    print("2. Invalid HTTP method...")
    response = requests.patch(f"{BASE_URL}/jobs")
    print_response(response, 405)
    
    print("3. Request with malformed JSON...")
    response = requests.post(f"{BASE_URL}/jobs", data='{"invalid": json}', headers=HEADERS)
    print_response(response, 400)

def run_comprehensive_tests():
    print("🚀 Starting Comprehensive API Tests")
    print(f"Target API: {BASE_URL}")
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        test_health_check()
        
        created_job_id = test_create_jobs()
        
        test_get_jobs()
        
        test_get_single_job(created_job_id)
        
        test_update_jobs(created_job_id)
        
        test_delete_jobs(created_job_id)
        
        test_scraping_endpoints()
        
        test_error_scenarios()
        
        print(f"\n🎉 All tests completed!")
        print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Is the API server running on http://localhost:5000?")
    except Exception as e:
        print(f"❌ Unexpected error during testing: {str(e)}")

if __name__ == "__main__":
    run_comprehensive_tests()