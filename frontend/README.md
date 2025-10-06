# Job Board Frontend

React application for managing job listings with CRUD operations and filtering.

## Quick Start

1. **Install dependencies**
   ```bash
   npm install
   ```

2. **Start development server**
   ```bash
   npm start
   ```

App runs on `http://localhost:3000`

## Features

- Create, edit, delete job listings
- Search and filter jobs
- Responsive design
- Form validation
- Loading states and error handling

## Tech Stack

- **React 19.2.0** - Frontend framework
- **Axios 1.6.0** - HTTP client
- **Create React App 5.0.1** - Build toolchain

## Project Structure

```
src/
├── Components/
│   ├── FilterSort.js   # Search and sorting
│   ├── JobForm.js      # Add/edit job form
│   ├── JobItem.js      # Individual job card
│   └── JobList.js      # Job listings container
├── Pages/
│   └── JobsPage.js     # Main page component
├── api.js              # API functions
├── App.js              # Root component
└── App.css             # Styling
```

## API Integration

Connects to backend API at `http://localhost:5000/api`:
- `GET /jobs` - Fetch jobs
- `POST /jobs` - Create job
- `PUT /jobs/:id` - Update job
- `DELETE /jobs/:id` - Delete job

## Available Scripts

- `npm start` - Development server
- `npm run build` - Production build
- `npm test` - Run tests
