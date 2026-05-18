cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-ai.txt
python manage.py migrate
python manage.py create_demo_user --username demo --password demo12345 --superuser
python manage.py test subscriptions
