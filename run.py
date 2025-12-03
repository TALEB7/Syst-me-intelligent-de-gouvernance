#!/usr/bin/env python3
"""
CDDTS - Lanceur principal de l'application
Demarre tous les services necessaires : Docker, MinIO, PostgreSQL, Frontend, Backend
"""

import subprocess
import sys
import time
import webbrowser
from pathlib import Path

def print_header(message):
    """Affiche un en-tete formate"""
    print("\n" + "=" * 60)
    print(f"  {message}")
    print("=" * 60 + "\n")

def print_step(step_num, total_steps, message):
    """Affiche une etape du processus"""
    print(f"[{step_num}/{total_steps}] {message}...")

def print_success(message):
    """Affiche un message de succes"""
    print(f"[OK] {message}")

def print_error(message):
    """Affiche un message d'erreur"""
    print(f"[ERREUR] {message}")

def check_docker():
    """Verifie que Docker est en cours d'execution"""
    try:
        result = subprocess.run(
            ["docker", "ps"],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0
    except Exception as e:
        print_error(f"Erreur lors de la verification de Docker: {e}")
        return False

def wait_for_postgres(max_attempts=30, delay=2):
    """Attend que PostgreSQL soit pret"""
    print("   Attente de PostgreSQL...")
    for attempt in range(1, max_attempts + 1):
        try:
            result = subprocess.run(
                ["docker", "exec", "postgres", "pg_isready", "-U", "admin", "-d", "governance_db"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                print_success(f"PostgreSQL pret (tentative {attempt}/{max_attempts})")
                return True
            else:
                print(f"   Tentative {attempt}/{max_attempts}... pas encore pret")
        except Exception as e:
            print(f"   Tentative {attempt}/{max_attempts}... erreur: {e}")
        
        time.sleep(delay)
    
    print_error(f"PostgreSQL n'est pas pret apres {max_attempts} tentatives")
    return False

def main():
    """Fonction principale"""
    print_header("CDDTS - Lancement de l'application")
    
    # Etape 1: Verification de Docker
    print_step(1, 6, "Verification de Docker")
    if not check_docker():
        print_error("Docker n'est pas en cours d'execution")
        print("   Veuillez demarrer Docker Desktop et relancer ce script")
        sys.exit(1)
    print_success("Docker est actif")
    
    # Etape 2: Demarrage des services Docker
    print_step(2, 6, "Demarrage des services Docker (MinIO + PostgreSQL)")
    try:
        subprocess.run(
            ["docker-compose", "up", "-d"],
            check=True,
            cwd=Path(__file__).parent
        )
        print_success("Services Docker demarres")
    except subprocess.CalledProcessError as e:
        print_error(f"Echec du demarrage des services Docker: {e}")
        sys.exit(1)
    
    # Etape 3: Attente de PostgreSQL
    print_step(3, 6, "Attente que PostgreSQL soit pret")
    if not wait_for_postgres():
        print_error("PostgreSQL n'a pas demarre correctement")
        print("   Verifiez les logs avec: docker logs postgres")
        sys.exit(1)
    
    # Etape 4: Initialisation de la base de donnees
    print_step(4, 6, "Initialisation de la base de donnees")
    try:
        result = subprocess.run(
            [sys.executable, "init_db.py"],
            cwd=Path(__file__).parent,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode != 0:
            print_error("Echec de l'initialisation de la base de donnees")
            print("\nSortie standard:")
            print(result.stdout)
            print("\nErreurs:")
            print(result.stderr)
            sys.exit(1)
        
        print_success("Base de donnees initialisee")
        if result.stdout.strip():
            print(result.stdout)
            
    except subprocess.TimeoutExpired:
        print_error("Timeout lors de l'initialisation de la base de donnees")
        sys.exit(1)
    except Exception as e:
        print_error(f"Erreur lors de l'initialisation: {e}")
        sys.exit(1)
    
    # Etape 5: Demarrage du serveur frontend
    print_step(5, 6, "Demarrage du serveur frontend (port 3000)")
    try:
        frontend_dir = Path(__file__).parent / "Frontend"
        frontend_process = subprocess.Popen(
            [sys.executable, "-m", "http.server", "3000", "--directory", str(frontend_dir)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
        time.sleep(2)
        
        if frontend_process.poll() is not None:
            print_error("Le serveur frontend n'a pas demarre")
            sys.exit(1)
        
        print_success("Serveur frontend demarre sur http://localhost:3000")
    except Exception as e:
        print_error(f"Erreur lors du demarrage du frontend: {e}")
        sys.exit(1)
    
    # Ouverture du navigateur
    print("\n   Ouverture du navigateur...")
    time.sleep(1)
    webbrowser.open("http://localhost:3000")
    
    # Etape 6: Demarrage du serveur backend
    print_step(6, 6, "Demarrage du serveur backend (port 8000)")
    print_success("Backend API demarre sur http://localhost:8000")
    print("\n" + "=" * 60)
    print("  Application lancee avec succes!")
    print("=" * 60)
    print("\nServices actifs:")
    print("  - Frontend:    http://localhost:3000")
    print("  - Backend API: http://localhost:8000")
    print("  - MinIO:       http://localhost:9001 (admin: minioadmin / minioadmin123)")
    print("  - PostgreSQL:  localhost:5432 (user: admin / admin123)")
    print("\nAppuyez sur CTRL+C pour arreter l'application\n")
    
    try:
        backend_dir = Path(__file__).parent / "Backend"
        subprocess.run(
            [sys.executable, "-m", "uvicorn", "src.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"],
            cwd=backend_dir
        )
    except KeyboardInterrupt:
        print_header("Arret de l'application...")
        print("\nArret du serveur frontend...")
        frontend_process.terminate()
        frontend_process.wait()
        
        print("Arret des services Docker...")
        subprocess.run(["docker-compose", "down"], cwd=Path(__file__).parent)
        print_success("Services arretes")
        print("\nAu revoir!")

if __name__ == "__main__":
    main()
