# Setup Django — SuQuelMobile

## Prerequisiti

Python 3.12 o superiore. Django 6.1 supporta Python 3.12–3.15 ([compatibilità](https://docs.djangoproject.com/en/6.1/releases/6.1/)).

### Windows

Scaricare e installare Python 3.15 usando l’installer dal [sito ufficiale](https://www.python.org/downloads/windows/). Nell’installer selezionare **Add Python to PATH**.

## senza ambiente virtuale

```apri powershell o cmd nella root dove vuoi inserire il progetto
py -3.15 --version
py -3.15 -m pip install --upgrade pip
py -3.15 -m pip install --user Django==6.1.4 asgiref==3.13.0 sqlparse==0.6.1 tzdata==2026.6
py -3.15 -m pip freeze --user > requirements.txt

py -3.15 -m django startproject config .
py -3.15 manage.py startapp showroom
```

## per avviare il server in locale
```
py manage.py runserver
```

### Linux — Ubuntu/Debian

```bash
sudo apt update
sudo apt install -y python3 python3-pip
python3 --version
```

## senza ambiente virtuale

```bash
mkdir SuQuelMobile
cd SuQuelMobile

python3 --version
python3 -m pip install --upgrade pip
python3 -m pip install --user Django==6.1.4 asgiref==3.13.0 sqlparse==0.6.1 tzdata==2026.6
python3 -m pip freeze --user > requirements.txt

python3 -m django startproject config .
python3 manage.py startapp showroom
```

Se `pip` segnala `externally-managed-environment`, usare la procedura con ambiente virtuale.

## Windows con ambiente virtuale (`.venv`)

```powershell
mkdir SuQuelMobile
cd SuQuelMobile

py -3.15 --version
py -3.15 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install Django==6.1.4 asgiref==3.13.0 sqlparse==0.6.1 tzdata==2026.6
pip freeze > requirements.txt

django-admin startproject config .
python manage.py startapp showroom
```

## Linux con ambiente virtuale (`.venv`)

```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv
python3 --version

mkdir SuQuelMobile
cd SuQuelMobile

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install Django==6.1.4 asgiref==3.13.0 sqlparse==0.6.1 tzdata==2026.6
pip freeze > requirements.txt

django-admin startproject config .
python manage.py startapp showroom
```

## Pacchetti registrati

Il comando `pip freeze > requirements.txt` registra i pacchetti installati nell’ambiente attivo. Il file atteso è:

```text
asgiref==3.13.0
Django==6.1.4
sqlparse==0.6.1
tzdata==2026.6
```

Per installarli successivamente da `requirements.txt`:

```bash
python -m pip install -r requirements.txt
```

## `.env.example`

Con la configurazione SQLite attuale, `.env.example` non viene usato e può essere rimosso. Django non legge automaticamente i file `.env`; `python-dotenv` serve solo se si decide di caricare configurazioni da un file `.env`.
