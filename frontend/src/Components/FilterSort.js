import React, { useState, useEffect } from 'react';

const FilterSort = ({ jobs, onFilteredJobsChange }) => {
  const [filters, setFilters] = useState({
    search: '',
    sortBy: 'title',
    sortOrder: 'asc'
  });
  const [error, setError] = useState('');

  useEffect(() => {
    applyFiltersAndSort();
  }, [jobs, filters]);

  const applyFiltersAndSort = () => {
    try {
      if (!jobs || !Array.isArray(jobs)) {
        onFilteredJobsChange([]);
        return;
      }

      let filteredJobs = jobs.filter(job => {
        if (!filters.search.trim()) return true;
        
        const searchLower = filters.search.toLowerCase();
        const title = job.title?.toLowerCase() || '';
        const company = job.company?.toLowerCase() || '';
        
        return title.includes(searchLower) || company.includes(searchLower);
      });

      filteredJobs.sort((a, b) => {
        let aValue, bValue;

        if (filters.sortBy === 'title') {
          aValue = a.title?.toLowerCase() || '';
          bValue = b.title?.toLowerCase() || '';
        } else if (filters.sortBy === 'company') {
          aValue = a.company?.toLowerCase() || '';
          bValue = b.company?.toLowerCase() || '';
        } else if (filters.sortBy === 'date') {
          aValue = new Date(a.createdAt || a.datePosted || 0);
          bValue = new Date(b.createdAt || b.datePosted || 0);
        } else {
          return 0;
        }

        if (filters.sortOrder === 'asc') {
          return aValue > bValue ? 1 : -1;
        } else {
          return aValue < bValue ? 1 : -1;
        }
      });

      onFilteredJobsChange(filteredJobs);
      setError('');
    } catch (err) {
      console.error('Error filtering/sorting jobs:', err);
      setError('Error applying filters. Showing all jobs.');
      onFilteredJobsChange(jobs || []);
    }
  };

  const handleFilterChange = (e) => {
    const { name, value } = e.target;
    setFilters(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const clearFilters = () => {
    setFilters({
      search: '',
      sortBy: 'title',
      sortOrder: 'asc'
    });
  };

  return (
    <div className="filter-sort" role="search" aria-label="Filter and sort jobs">
      <div className="filter-sort-header">
        <h3>Filter & Sort Jobs</h3>
        {error && (
          <div className="message error" role="alert" aria-live="polite">
            {error}
          </div>
        )}
      </div>

      <div className="filter-sort-controls">
        <div className="search-group">
          <label htmlFor="search-input" className="visually-hidden">
            Search jobs by title or company
          </label>
          <input
            type="text"
            id="search-input"
            name="search"
            placeholder="Search by title or company..."
            value={filters.search}
            onChange={handleFilterChange}
            className="search-input"
            aria-describedby="search-help"
          />
          <div id="search-help" className="sr-only">
            Type to filter jobs by title or company name
          </div>
        </div>

        <div className="sort-controls">
          <div className="sort-group">
            <label htmlFor="sort-by-select">Sort by:</label>
            <select
              id="sort-by-select"
              name="sortBy"
              value={filters.sortBy}
              onChange={handleFilterChange}
              className="sort-select"
            >
              <option value="title">Job Title</option>
              <option value="company">Company</option>
              <option value="date">Date Posted</option>
            </select>
          </div>

          <div className="sort-group">
            <label htmlFor="sort-order-select">Order:</label>
            <select
              id="sort-order-select"
              name="sortOrder"
              value={filters.sortOrder}
              onChange={handleFilterChange}
              className="sort-select"
            >
              <option value="asc">Ascending</option>
              <option value="desc">Descending</option>
            </select>
          </div>
        </div>

        <button 
          type="button"
          onClick={clearFilters}
          className="btn btn-secondary clear-filters-btn"
          aria-label="Clear all filters and reset sorting"
        >
          Clear Filters
        </button>
      </div>

      <div className="filter-results" aria-live="polite">
        {jobs && (
          <p className="results-count">
            Showing {jobs.length > 0 ? 
              `${Math.min(jobs.length, 999)}` : '0'} 
            {jobs.length === 1 ? ' job' : ' jobs'}
          </p>
        )}
      </div>
    </div>
  );
};

export default FilterSort;