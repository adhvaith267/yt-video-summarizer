import os
import logging
from dotenv import load_dotenv
from flask import Flask
from routes.main import main_routes

def create_app():
    """
    Creates and configures a new Flask application.
    
    This function acts as an application factory. It initializes the Flask app,
    configures services like Gemini, registers the blueprints for routes,
    and sets up basic logging.
    
    Returns:
        The configured Flask app instance.
    """
    # Set up basic logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

    # Initialize Gemini API
    load_dotenv()
    if not os.getenv("GEMINI_API_KEY"):
        logging.warning("GEMINI_API_KEY is not set; summaries will fail until it is added to .env.")
    else:
        logging.info("Gemini API key found.")

    # Create and configure the Flask app
    app = Flask(__name__)
    
    # Register the blueprint for the main routes
    app.register_blueprint(main_routes)
    
    return app

if __name__ == '__main__':
    # Create the app using the factory
    app = create_app()
    # Run the app in debug mode
    # For production, use a proper WSGI server like Gunicorn or Waitress
    app.run(debug=True, port=int(os.getenv("PORT", 5000)))
