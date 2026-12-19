# 🌾 Apna Anaj – Farmer Crop Price Forecasting Platform

**Helping farmers make informed crop-selling decisions through price trends, forecasting, and simple market insights.**

Apna Anaj is a farmer-focused web application designed to display agricultural commodity prices, analyze historical price trends, forecast possible future prices, and provide simple Sell / Hold guidance.

The project combines a three-tier application architecture with Docker containerization and AWS deployment.

---

## 📌 Project Overview

Farmers often face uncertainty when deciding when to sell their harvested crops. Market prices fluctuate due to demand, supply, weather, seasonality, and other factors.

Apna Anaj aims to make agricultural price information easier to understand through a simple dashboard.

### Main Objectives

- Display agricultural commodity prices.
- Analyze historical price movements.
- Forecast possible future crop prices.
- Provide simple selling guidance.
- Support English and Hindi languages.
- Build a scalable and containerized application.

## 👨‍🌾 Benefits for Farmers

| Feature | Benefit |
|---|---|
| Crop Price Dashboard | View available crop-price information |
| Price History | Understand previous price movements |
| Price Forecast | Explore possible future prices |
| Sell / Hold Guidance | Support better selling decisions |
| Seasonal Trends | Understand monthly price patterns |
| Hindi and English | Make information easier to understand |

**Important:** The currently demonstrated application uses illustrative sample prices. These are not guaranteed live mandi rates. Real Agmarknet data integration is a planned enhancement.

---

## 🏗️ System Architecture – Three-Tier Architecture

Apna Anaj follows a three-tier architecture. Each tier has a separate responsibility.

```mermaid
flowchart TD
    A["👨‍🌾 Farmer / User Browser"]
    B["AWS EC2 Instance"]
    C["Tier 1: Presentation Layer<br/>Nginx + HTML + CSS + JavaScript"]
    D["Tier 2: Application Layer<br/>FastAPI + Python + Forecast Engine"]
    E["Tier 3: Data Layer<br/>PostgreSQL 16"]
    F["Docker Compose"]
    
    A -->|"HTTP Request :80"| B
    B --> C
    C -->|"/api/* requests"| D
    D -->|"SQL Queries"| E
    E -->|"Database Results"| D
    D -->|"JSON Response"| C
    C -->|"Dashboard Output"| A
    F -.-> C
    F -.-> D
    F -.-> E
```

### Tier 1 – Presentation Layer (Frontend)

**Technologies:** HTML, CSS, JavaScript, Nginx

Responsibilities:

- Displays the farmer dashboard.
- Shows crop prices and historical charts.
- Displays forecast information and selling suggestions.
- Supports English and Hindi.
- Sends API requests to the backend.

Nginx serves the frontend and forwards `/api/` requests to the FastAPI backend.

### Tier 2 – Application Layer (Backend)

**Technologies:** Python, FastAPI, NumPy, Pandas

Responsibilities:

- Handles API requests from the frontend.
- Retrieves crop and price information.
- Processes historical price data.
- Generates future price forecasts.
- Calculates confidence information and Sell / Hold guidance.
- Communicates with PostgreSQL.

### Tier 3 – Data Layer (Database)

**Technology:** PostgreSQL 16

Responsibilities:

- Stores crop information.
- Stores daily crop-price records.
- Provides historical data to the backend.
- Maintains persistent data using a Docker volume.

---

## 🔄 Application Request Flow

1. A farmer opens the Apna Anaj website.
2. Nginx serves the frontend dashboard.
3. The farmer selects a crop.
4. JavaScript sends a request to the FastAPI backend.
5. FastAPI retrieves the required information from PostgreSQL.
6. The forecasting engine processes the historical prices.
7. The backend returns the result in JSON format.
8. The frontend displays price trends, forecasts, and selling guidance.

---

## 📈 Forecasting Methodology

The forecasting engine analyzes historical crop prices to estimate possible future movements.

The current model uses:

1. Log-transformed price data to analyze percentage changes.
2. Trend analysis to identify longer-term movements.
3. Yearly seasonality to capture recurring price patterns.
4. A shock component to model recent price changes.
5. An 80% forecast interval to communicate uncertainty.
6. Backtesting by forecasting the final 30 days of historical data and comparing predictions with actual values.

The application uses the forecast to generate simple Sell / Hold guidance.

**Note:** Forecasts are estimates, not guaranteed market prices or financial outcomes.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Web Server | Nginx |
| Backend | Python, FastAPI |
| Data Processing | NumPy, Pandas |
| Database | PostgreSQL 16 |
| Containerization | Docker |
| Container Orchestration | Docker Compose |
| Cloud Platform | AWS EC2 |
| Version Control | Git, GitHub |
| CI/CD | GitHub Actions workflow definitions |
| Infrastructure as Code | Terraform configuration |
| Testing | Pytest |

---

## 🐳 Docker Architecture

Docker packages the application tiers into separate containers.

| Container | Responsibility |
|---|---|
| Frontend | Serves the dashboard using Nginx |
| Backend | Runs FastAPI and forecasting logic |
| Database | Stores crop and price records |

Docker Compose manages the containers, their network communication, startup dependencies, health checks, and persistent database storage.

### Docker Workflow

```mermaid
flowchart TD
    A["Source Code"] --> B["Docker Build"]
    B --> C["Frontend Image"]
    B --> D["Backend Image"]
    E["PostgreSQL Image"] --> F["Docker Compose"]
    C --> F
    D --> F
    F --> G["Three Running Containers"]
    G --> H["Health Checks"]
    H --> I["Application Available"]
```

### Run the Application with Docker

Prerequisites:

- Git
- Docker Engine
- Docker Compose plugin

Clone the repository:

```bash
git clone https://github.com/wankhedemegha848-a11y/apna-anaj.git
cd apna-anaj
```

Configure environment variables using the example environment file, if present:

```bash
cp .env.example .env
```

Edit `.env` and set a strong database password.

Validate the Compose configuration:

```bash
sudo docker compose config
```

Build and start the services:

```bash
sudo docker compose up -d --build
```

Check running containers:

```bash
sudo docker compose ps
```

View logs:

```bash
sudo docker compose logs -f
```

Open the application:

```text
http://localhost
```

Stop the containers:

```bash
sudo docker compose down
```

To remove the database volume as well (this permanently deletes its stored data):

```bash
sudo docker compose down -v
```

**Repository layout check:** The Compose configuration expects `frontend/` and `backend/` build directories. Confirm those directories and their Dockerfiles exist in the cloned repository before running the build. The currently published root file listing needs to be aligned with those paths.

---

## ☁️ AWS Deployment Architecture

The application is designed to run on an AWS EC2 instance.

```mermaid
flowchart TD
    U["Farmer / Browser"]
    SG["AWS Security Group"]
    EC2["AWS EC2 Instance"]
    NG["Nginx :80"]
    API["FastAPI :8000"]
    DB["PostgreSQL :5432"]
    
    U -->|"HTTP :80"| SG
    SG --> EC2
    EC2 --> NG
    NG --> API
    API --> DB
```

### AWS Components

- **EC2:** Hosts the containerized application.
- **VPC:** Provides the cloud networking environment.
- **Security Group:** Controls inbound network access.
- **Docker:** Runs the application containers.
- **Docker Compose:** Coordinates the three services.

### Security Considerations

- Expose only the required public web ports.
- Restrict SSH access to an administrator IP address.
- Keep backend and database ports private.
- Store credentials in environment variables or a secure secrets service.
- Use HTTPS and a valid TLS certificate for production.

---

## 🔌 API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Checks application and database health |
| GET | `/api/crops` | Returns available crops and price summaries |
| GET | `/api/prices/{crop}?days=180` | Returns historical price information |
| GET | `/api/forecast/{crop}?horizon=30` | Returns forecast and selling guidance |
| GET | `/api/seasonality/{crop}` | Returns monthly seasonal patterns |

Interactive API documentation:

```text
http://localhost/docs
```

---

## 🔐 DevOps Practices

- Separate application tiers.
- Containerized deployment with Docker.
- Docker Compose service dependencies and health checks.
- Persistent database storage using Docker volumes.
- Environment-based database configuration.
- GitHub version control.
- Automated testing and image-build workflow definitions.
- Terraform configuration for infrastructure provisioning.

**Deployment status:** The documented EC2 release was performed using Docker Compose. GitHub Actions workflows and Terraform configuration are present as project assets, but should not be described as an active production pipeline until their paths, configuration, and successful execution are verified.

---

## 🚀 Future Enhancements

1. Integrate real Agmarknet mandi price data.
2. Add daily automated price-data ingestion.
3. Include weather and seasonal factors in forecasting.
4. Add location-based mandi comparisons.
5. Introduce HTTPS and a custom domain.
6. Activate and validate automated CI/CD deployment.
7. Move PostgreSQL to Amazon RDS.
8. Improve the farmer experience for mobile devices.

---

## ⚠️ Current Limitations

- The demonstration uses illustrative sample crop prices.
- Forecasting depends on historical price information.
- Weather, government policy, and local mandi variations are not fully included.
- Forecast results are estimates and may differ from actual market prices.
- The deployment is currently based on a single EC2 instance.

---

## 🎯 Project Outcome

Apna Anaj demonstrates how a farmer-focused application can combine web development, forecasting, databases, Docker, and AWS infrastructure.

The project aims to make crop-price information easier to understand and support informed agricultural selling decisions.

---

## 👩‍💻 Author

**Megha Vilas Wankhede**

GitHub: https://github.com/wankhedemegha848-a11y

Project Repository: https://github.com/wankhedemegha848-a11y/apna-anaj

**Built with the goal of making agricultural information more accessible to farmers.** 🌱
