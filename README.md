# SuQuelMobile

Gestionale per uno showroom di arredamento, sviluppato con Django 5.2 e MySQL. Permette di gestire clienti, catalogo, ordini, approvvigionamenti, spedizioni, pagamenti e giacenze.

## Installazione locale

Segui la sezione del tuo sistema operativo, poi prosegui con la configurazione comune. Se hai già scaricato il progetto, apri il terminale nella cartella che contiene `manage.py` e salta i comandi `git clone` e `cd`.

### Windows · PowerShell

Installa Python 3.12 o successivo, Git e MySQL Server 8.0 o 8.4. Assicurati che Python sia nel `PATH` e che il servizio MySQL sia avviato.

```powershell
git clone https://github.com/Tomorrow-tm/suquelmobile.git
cd suquelmobile
python -m venv .venv
<<<<<<< HEAD
.\.venv\Scripts\Activate.ps1
```

Per riattivare l'ambiente in un nuovo terminale, esegui `.\.venv\Scripts\Activate.ps1` dalla cartella del progetto.
=======
.\.venv\Scripts\Activate.ps1
```

Per riattivare l'ambiente in un nuovo terminale, esegui `.\.venv\Scripts\Activate.ps1` dalla cartella del progetto.
>>>>>>> d4767d02e6f590393b97a8f3b79f4f347e5b7cc9

### Linux · Bash

L'esempio usa Ubuntu 24.04 e include le librerie necessarie per compilare `mysqlclient`. Su altre distribuzioni usa i pacchetti equivalenti per Python 3.12 o successivo e MySQL 8.0 o 8.4.

```bash
sudo apt update
sudo apt install git python3 python3-venv python3-dev build-essential pkg-config libmysqlclient-dev mysql-server
sudo systemctl start mysql

git clone https://github.com/Tomorrow-tm/suquelmobile.git
cd suquelmobile
python3 -m venv .venv
source .venv/bin/activate
```

Per riattivare l'ambiente in un nuovo terminale, esegui `source .venv/bin/activate` dalla cartella del progetto.

## Configurazione comune

Esegui i comandi dalla cartella di `manage.py` con l'ambiente virtuale attivo.

### 1. Installa le dipendenze

```sh
python -m pip install -r requirements.txt
```

### 2. Prepara MySQL

Apri una sessione MySQL come amministratore, ad esempio con MySQL Workbench su Windows o `sudo mysql` su Ubuntu. Crea il database e un utente locale, sostituendo `PASSWORD_LOCALE` con una password a tua scelta.

```sql
CREATE DATABASE suquelmobile CHARACTER SET utf8mb4;
CREATE USER 'suquel'@'127.0.0.1' IDENTIFIED BY 'PASSWORD_LOCALE';
GRANT ALL PRIVILEGES ON `suquelmobile`.* TO 'suquel'@'127.0.0.1';
GRANT ALL PRIVILEGES ON `test\_suquelmobile`.* TO 'suquel'@'127.0.0.1';
```

L'ultimo comando consente a Django di creare ed eliminare il database temporaneo dei test.

### 3. Configura il file `.env`

Se `.env` esiste già, conserva i valori locali e verifica che corrispondano alla configurazione MySQL. Al primo avvio, copia `.env.example` nella stessa cartella con il nome `.env`.

| Sistema | Comando |
| --- | --- |
| Windows | `Copy-Item .env.example .env` |
| Linux | `cp .env.example .env` |

Genera una chiave locale per Django.

```sh
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Apri `.env`, inserisci la password scelta per MySQL e copia la chiave appena generata in `SECRET_KEY`.

```dotenv
DB_NAME=suquelmobile
DB_USER=suquel
DB_PASSWORD=PASSWORD_LOCALE
DB_HOST=127.0.0.1
DB_PORT=3306
SECRET_KEY=CHIAVE_GENERATA
```

Il file `.env` contiene credenziali locali ed è escluso da Git.

### 4. Inizializza il progetto

```sh
python manage.py migrate
python manage.py createsuperuser
```

Il secondo comando crea il primo amministratore del gestionale. Usa l'e-mail e la password di questo account per accedere.

## Avvio

```sh
python manage.py runserver
```

- [Gestionale](http://127.0.0.1:8000/) per le attività dello showroom.
- [Django Admin](http://127.0.0.1:8000/admin/) per gestire dipendenti, produttori, articoli e opzioni.

Per arrestare il server premi `Ctrl+C`. Agli avvii successivi basta avviare MySQL, attivare l'ambiente virtuale e lanciare `python manage.py runserver`.

## Test

```sh
python manage.py test
```

Django esegue i test su `test_suquelmobile` e lo elimina al termine. Se tutti i test passano, il terminale mostra `OK`.
