# SuQuelMobile

Gestionale per lo showroom di arredamento SuQuelMobile (progetto di Ingegneria del Software).
I dipendenti gestiscono catalogo, clienti, ordini, approvvigionamento, spedizioni,
pagamenti e magazzino.

**Tecnologie:** Python 3.12+, Django 5.2, MySQL 8.0 o 8.4.
Usare **Django 5.2** (non la 6.x, che non supporta MySQL 8.0): la versione giusta è già in `requirements.txt`.

## 1. Prerequisiti

Servono: **Python 3.12+**, **Git**, **MySQL con MySQL Workbench** e **VS Code**.
Dopo ogni installazione **chiudere e riaprire VS Code/il terminale**, altrimenti i comandi non vengono riconosciuti.

### Windows

1. **Python** (3.12 o successivo): scaricare l'installer da https://www.python.org/downloads/windows/ ed eseguirlo, **spuntando "Add python.exe to PATH"** nella prima schermata.
   Verifica (PowerShell): `python --version`
2. **Git**: scaricare da https://git-scm.com/download/win e installare lasciando tutte le opzioni predefinite.
   Verifica: `git --version`
   Poi configurare nome ed e-mail (gli stessi dell'account GitHub):
   ```
   git config --global user.name "Nome Cognome"
   git config --global user.email "email@esempio.it"
   ```
3. **MySQL Server e Workbench** (versione 8.0 o 8.4): scaricare il "MySQL Installer" da https://dev.mysql.com/downloads/installer/ e installare *MySQL Server* e *MySQL Workbench*. Durante l'installazione **annotare la password dell'utente `root`**: servirà nel file `.env`.
4. **VS Code**: scaricare da https://code.visualstudio.com/ e installare le estensioni **Python** (Microsoft) e **Django** dal pannello Estensioni (Ctrl+Shift+X).

### Linux (Ubuntu/Debian)

```bash
sudo apt update
sudo apt install -y python3 python3-pip python3-venv git libmysqlclient-dev pkg-config build-essential python3-dev
sudo apt install -y mysql-server
sudo systemctl start mysql
```
- Verifica: `python3 --version` e `git --version`.
- Configurare Git come sopra (`git config --global ...`).
- MySQL Workbench (facoltativo): https://dev.mysql.com/downloads/workbench/ oppure usare il terminale: `sudo mysql`.
- Il `root` di MySQL su Ubuntu può non avere password: in tal caso creare un utente dedicato da `sudo mysql`:
  ```sql
  CREATE USER 'suquel'@'localhost' IDENTIFIED BY 'scegli_una_password';
  GRANT ALL PRIVILEGES ON *.* TO 'suquel'@'localhost';
  ```
  e usare quell'utente e quella password nel file `.env` (`DB_USER`, `DB_PASSWORD`).
- VS Code: https://code.visualstudio.com/ (pacchetto `.deb`), con le estensioni Python e Django.

### macOS

Con Homebrew (https://brew.sh):
```bash
brew install python git mysql pkg-config
brew services start mysql
```
VS Code e Workbench si scaricano dai link sopra.

### Controllo finale

Dal terminale i seguenti comandi devono rispondere con un numero di versione:
```
python --version      (su Linux/Mac: python3 --version)
git --version
mysql --version
```
Se `mysql` non viene riconosciuto su Windows ma Workbench funziona, non è un problema: serve solo il server in esecuzione.

## 2. Installazione (una volta sola)

1. Scaricare il progetto (**non** eseguire `startproject` o `startapp`: esistono già):
   ```
   git clone https://github.com/TUO_UTENTE/suquelmobile.git
   cd suquelmobile
   ```
2. Creare e attivare l'ambiente virtuale:
   - Windows (PowerShell): `python -m venv .venv` poi `.venv\Scripts\Activate.ps1`
     (se dà errore di permessi: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)
   - Linux/Mac: `python3 -m venv .venv` poi `source .venv/bin/activate`

   Quando funziona compare `(.venv)` all'inizio della riga. In VS Code: *Ctrl+Shift+P → Python: Select Interpreter* e scegliere quello in `.venv`.
3. Installare le librerie:
   ```
   pip install -r requirements.txt
   ```
   (Su Ubuntu, se compare `externally-managed-environment`, significa che l'ambiente virtuale non è attivo.)
4. In MySQL Workbench creare un database vuoto chiamato `suquelmobile`, con codifica `utf8mb4`.
5. Copiare `.env.example` in `.env` e inserire la propria password MySQL.
   Il file `.env` contiene dati personali e **non va mai caricato su GitHub** (è già escluso da `.gitignore`).
6. Creare le tabelle e il primo amministratore:
   ```
   python manage.py migrate
   python manage.py createsuperuser
   ```

## 3. Avvio

```
python manage.py runserver
```
Aprire http://127.0.0.1:8000 e accedere con l'amministratore creato.
Solo gli amministratori possono aggiungere dipendenti e modificare il catalogo.

## 4. Test

```
python manage.py test
```
Devono passare tutti i test (`OK`). Il database di prova è temporaneo: i dati veri non vengono toccati.

## 5. Lavorare in gruppo

- Prima di iniziare: `git pull`. Dopo aver lavorato: `git add .`, `git commit -m "descrizione"`, `git push`.
- Dopo un `git pull`, se compaiono nuove migrazioni: `python manage.py migrate`.
- Se si cambia un modello: `python manage.py makemigrations`, poi commit e push della migrazione
  (cartella `showroom/migrations/`) e avvisare gli altri.
- Dividersi i file per evitare conflitti.
- Non aggiungere nuove librerie senza aggiornare `requirements.txt` (`pip freeze > requirements.txt`).

## 6. Struttura del codice

- `showroom/models/`: dati e regole di business (`people.py`, `catalog.py`, `order.py`)
- `showroom/services/`: i controller del progetto (un modulo per controller)
- `showroom/views/`, `forms.py`, `urls.py`, `templates/`: pagine web
- `showroom/tests.py`: unit test
- `config/`: impostazioni del progetto Django