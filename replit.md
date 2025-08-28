# Overview

This is an Instagram Follower Battle Arena game built with Flask and HTML5 Canvas. The application fetches a user's Instagram followers and creates an interactive physics-based battle arena where follower profile pictures are represented as players that automatically move around, collide with each other, and get eliminated by falling into moving holes. The last remaining player wins and is displayed with fireworks effects. The game features mobile-responsive design, customizable settings (arena size, player size, game speed), and fullscreen mode.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Single-page application** using vanilla HTML5, CSS3, and JavaScript
- **Canvas-based game engine** for real-time physics simulation and rendering
- **Mobile-responsive design** supporting both portrait and landscape orientations
- **Modular UI components** with separate login, settings, and game interfaces
- **Fullscreen API integration** for immersive gaming experience

## Backend Architecture
- **Flask web framework** serving as a lightweight REST API server
- **Single-file application structure** (app.py) for simplicity and Replit deployment
- **Session-based authentication** using global variables for demo purposes
- **Image processing pipeline** using PIL for profile picture manipulation
- **RESTful endpoints** for Instagram authentication, follower fetching, and game data

## Data Storage
- **File-based session persistence** using JSON files for Instagram login state
- **In-memory caching** with @lru_cache decorators for performance optimization
- **No database dependency** - simple file storage for demonstration purposes

## Authentication & Authorization
- **Instagram authentication** via instagrapi library (unofficial Instagram API)
- **Session management** through JSON file persistence
- **Basic error handling** for login failures and 2FA challenges

## Game Engine Design
- **Physics simulation** with collision detection and gravity effects
- **Automatic player movement** with random velocities and bouncing mechanics
- **Dynamic hole system** with configurable count and automatic movement
- **Winner detection logic** with special effects rendering
- **Configurable game parameters** (speed, arena size, player size)

# External Dependencies

## Core Dependencies
- **Flask** - Web framework for HTTP server and API endpoints
- **instagrapi** - Unofficial Instagram API client for follower data access
- **PIL (Pillow)** - Image processing for profile picture manipulation
- **requests** - HTTP client for external image fetching

## Instagram Integration
- **Instagram Graph API alternative** - Uses instagrapi for accessing follower data
- **Profile image fetching** - Direct HTTP requests to Instagram CDN URLs
- **Session persistence** - Custom session management for Instagram authentication

## Browser APIs
- **Canvas API** - For game rendering and physics visualization
- **Fullscreen API** - For immersive game experience
- **Responsive Web Design** - CSS media queries for mobile compatibility

## Deployment Platform
- **Replit hosting** - Designed specifically for Replit cloud IDE deployment
- **Environment variables** - Session secrets and configuration management
- **Static file serving** - Flask serves all frontend assets directly