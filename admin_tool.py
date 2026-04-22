#!/usr/bin/env python3
"""
AdminSys Manager — Module Python
Données RÉELLES via psutil (cross-platform : Windows / Linux / macOS)
"""

import sys, os, platform, socket, datetime, subprocess, time

try:
    import psutil
except ImportError:
    print("\n  [ERREUR] psutil est requis.")
    print("  Installez-le : pip install psutil\n")
    sys.exit(1)

IS_WINDOWS = platform.system() == "Windows"
IS_LINUX   = platform.system() == "Linux"

class C:
    R  = "\033[0m";  B  = "\033[1m";  D  = "\033[2m"
    RE = "\033[91m"; GR = "\033[92m"; YE = "\033[93m"
    CY = "\033[96m"; WH = "\033[97m"; MA = "\033[95m"

if IS_WINDOWS:
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleMode(ctypes.windll.kernel32.GetStdHandle(-11), 7)
    except Exception:
        pass

def header(title):
    w = 54
    print(f"\n{C.B}{C.CY}{'═'*w}{C.R}")
    print(f"{C.B}{C.CY}  {title.center(w-4)}{C.R}")
    print(f"{C.B}{C.CY}{'═'*w}{C.R}\n")

def section(title):
    print(f"\n{C.B}{C.YE}  ▶  {title}{C.R}")
    print(f"  {C.D}{'─'*48}{C.R}")

def row(label, value, color=C.WH):
    print(f"  {C.CY}{label:<28}{C.R}{color}{value}{C.R}")

def bar(pct, width=28):
    filled = int(pct / 100 * width)
    empty  = width - filled
    color  = C.RE if pct >= 85 else (C.YE if pct >= 60 else C.GR)
    return f"{color}{'█'*filled}{C.D}{'░'*empty}{C.R} {color}{pct:5.1f}%{C.R}"

def bytes_hr(n):
    for u in ["o","Ko","Mo","Go","To"]:
        if n < 1024: return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} Po"

def run(cmd, shell=True):
    try:
        r = subprocess.run(cmd, shell=shell, capture_output=True, text=True, timeout=8)
        return r.stdout.strip()
    except Exception:
        return ""

# ── A. INFORMATIONS SYSTÈME ───────────────────────────────────────────────────
def module_system():
    header("INFORMATIONS SYSTÈME")
    section("Système d'exploitation")
    row("OS",           platform.system())
    row("Version",      platform.version()[:54])
    row("Release",      platform.release())
    row("Architecture", platform.machine())
    proc = platform.processor()
    row("Processeur",   (proc[:50] if proc else "N/A"))
    if IS_WINDOWS:
        try:
            import winreg
            key  = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows NT\CurrentVersion")
            prod = winreg.QueryValueEx(key, "ProductName")[0]
            bld  = winreg.QueryValueEx(key, "CurrentBuildNumber")[0]
            row("Édition Windows", prod)
            row("Build",           bld)
        except Exception:
            pass
    row("Nom de machine", socket.gethostname(), C.GR)
    try: row("FQDN", socket.getfqdn())
    except Exception: pass

    section("Temps de fonctionnement (Uptime)")
    boot_ts  = psutil.boot_time()
    boot_dt  = datetime.datetime.fromtimestamp(boot_ts)
    uptime_s = int(time.time() - boot_ts)
    d = uptime_s//86400; h=(uptime_s%86400)//3600; m=(uptime_s%3600)//60; s=uptime_s%60
    row("Uptime",     f"{d}j {h:02d}h {m:02d}m {s:02d}s", C.GR)
    row("Démarré le", boot_dt.strftime("%Y-%m-%d  %H:%M:%S"))
    row("Maintenant", datetime.datetime.now().strftime("%Y-%m-%d  %H:%M:%S"))

    section("Réseau")
    addrs = psutil.net_if_addrs()
    stats = psutil.net_if_stats()
    printed = 0
    for iface, addr_list in addrs.items():
        if iface in ("lo","Loopback Pseudo-Interface 1"): continue
        st = stats.get(iface)
        if st and not st.isup: continue
        for addr in addr_list:
            if addr.family == socket.AF_INET:
                row(f"IP ({iface[:18]})", addr.address, C.GR if printed==0 else C.WH)
                if addr.netmask: row("  Masque", addr.netmask, C.D)
                printed += 1; break
    if printed == 0: row("Réseau","Aucune interface active",C.D)

    section("Environnement Python")
    row("Version Python", sys.version.split()[0])
    row("Exécutable",     sys.executable[:52])
    row("psutil",         psutil.__version__)
    print()

# ── B. SURVEILLANCE DES PERFORMANCES ─────────────────────────────────────────
def module_monitor():
    header("SURVEILLANCE DES PERFORMANCES")

    section("Processeur (CPU)")
    print(f"  {C.D}Mesure en cours (1 seconde)...{C.R}")
    cpu_pct  = psutil.cpu_percent(interval=1)
    cpu_per  = psutil.cpu_percent(interval=None, percpu=True)
    freq     = psutil.cpu_freq()
    cpu_log  = psutil.cpu_count(logical=True)
    cpu_phys = psutil.cpu_count(logical=False)

    row("Modèle",         (platform.processor()[:50] or "N/A"))
    row("Cœurs physiques",str(cpu_phys or "N/A"))
    row("Cœurs logiques", str(cpu_log  or "N/A"))
    if freq:
        row("Fréquence", f"{freq.current:.0f} MHz"
            + (f"  (max {freq.max:.0f} MHz)" if freq.max else ""))
    row("Utilisation", bar(cpu_pct))
    if cpu_per and len(cpu_per) > 1:
        for i, p in enumerate(cpu_per):
            row(f"  Cœur {i}", bar(p, 20))
    if hasattr(psutil, "getloadavg"):
        try:
            la = psutil.getloadavg()
            row("Load avg (1/5/15min)", f"{la[0]:.2f}  {la[1]:.2f}  {la[2]:.2f}")
        except Exception: pass

    section("Mémoire vive (RAM)")
    vm = psutil.virtual_memory()
    sw = psutil.swap_memory()
    row("Total",       bytes_hr(vm.total))
    row("Utilisée",    f"{bytes_hr(vm.used)}  /  {bytes_hr(vm.total)}")
    row("Disponible",  bytes_hr(vm.available), C.GR)
    row("Utilisation", bar(vm.percent))
    if sw.total > 0:
        row("Swap total",    bytes_hr(sw.total))
        row("Swap utilisée", bar(sw.percent))
    else:
        row("Swap", "Non configurée / désactivée", C.D)

    section("Espace disque (partitions réelles)")
    print(f"  {C.B}{C.CY}{'Partition':<20}{'Total':>9}{'Utilisé':>9}{'Libre':>9}  Usage{C.R}")
    print(f"  {C.D}{'─'*60}{C.R}")
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
        except PermissionError:
            continue
        color = C.RE if usage.percent>=85 else (C.YE if usage.percent>=60 else C.GR)
        print(f"  {C.WH}{part.mountpoint[:19]:<20}{C.R}"
              f"{bytes_hr(usage.total):>9}{bytes_hr(usage.used):>9}"
              f"{bytes_hr(usage.free):>9}  {color}{usage.percent:5.1f}%{C.R}")
    try:
        io = psutil.disk_io_counters()
        if io:
            row("Lectures totales",  bytes_hr(io.read_bytes))
            row("Écritures totales", bytes_hr(io.write_bytes))
    except Exception: pass

    section("Top 5 processus (CPU% réel — mesure 0.5s)")
    # 1ère passe pour initialiser les compteurs
    for p in psutil.process_iter(["pid","name","username","cpu_percent","memory_percent"]):
        try: p.info
        except Exception: pass
    time.sleep(0.5)
    # 2ème passe — valeurs réelles
    procs = []
    for p in psutil.process_iter(["pid","name","username","cpu_percent","memory_percent"]):
        try: procs.append(p.info)
        except Exception: pass
    top5 = sorted(procs, key=lambda x: x.get("cpu_percent") or 0, reverse=True)[:5]
    print(f"  {C.B}{C.CY}{'PID':>7}  {'Utilisateur':<14}{'CPU%':>7}{'MEM%':>7}  Processus{C.R}")
    print(f"  {C.D}{'─'*58}{C.R}")
    for p in top5:
        cpu  = p.get("cpu_percent") or 0.0
        mem  = p.get("memory_percent") or 0.0
        name = (p.get("name") or "N/A")[:30]
        user = (p.get("username") or "N/A")[:13]
        pid  = p.get("pid", 0)
        clr  = C.RE if cpu>50 else (C.YE if cpu>10 else C.WH)
        print(f"  {C.D}{pid:>7}{C.R}  {C.CY}{user:<14}{C.R}{clr}{cpu:>7.1f}{C.R}{C.WH}{mem:>7.1f}{C.R}  {name}")

    section("Réseau (I/O cumulés)")
    try:
        net = psutil.net_io_counters()
        row("Données reçues",   bytes_hr(net.bytes_recv))
        row("Données envoyées", bytes_hr(net.bytes_sent))
        row("Paquets reçus",    f"{net.packets_recv:,}")
        row("Paquets envoyés",  f"{net.packets_sent:,}")
        row("Erreurs totales",  str(net.errin + net.errout))
    except Exception:
        row("I/O réseau", "Non disponible", C.D)
    print()

# ── C. GESTION DES UTILISATEURS ───────────────────────────────────────────────
def module_users():
    header("GESTION DES UTILISATEURS")
    while True:
        print(f"\n  {C.B}Sous-menu Utilisateurs :{C.R}")
        print(f"  {C.CY}1){C.R} Vérifier existence d'un utilisateur")
        print(f"  {C.CY}2){C.R} Afficher les infos d'un utilisateur")
        print(f"  {C.CY}3){C.R} Lister tous les utilisateurs")
        print(f"  {C.CY}4){C.R} Ajouter un utilisateur")
        print(f"  {C.CY}5){C.R} Supprimer un utilisateur")
        print(f"  {C.CY}0){C.R} Retour\n")
        choice = input(f"  {C.B}Votre choix : {C.R}").strip()
        if choice == "0": break

        elif choice == "1":
            username = input("  Nom d'utilisateur : ").strip()
            if not username: continue
            if IS_WINDOWS:
                out = run(f'net user "{username}"')
                exists = any(k in out for k in ["Nom complet","Full Name","User name"])
            else:
                import pwd
                try: pwd.getpwnam(username); exists=True
                except KeyError: exists=False
            if exists: print(f"\n  {C.GR}✔  L'utilisateur '{username}' EXISTE.{C.R}")
            else:       print(f"\n  {C.RE}✘  L'utilisateur '{username}' n'existe PAS.{C.R}")

        elif choice == "2":
            username = input("  Nom d'utilisateur : ").strip()
            if not username: continue
            section(f"Infos : {username}")
            if IS_WINDOWS:
                out = run(f'net user "{username}"')
                if out:
                    for line in out.split("\n"):
                        if line.strip(): print(f"  {C.WH}{line}{C.R}")
                else: print(f"  {C.RE}✘  Introuvable.{C.R}")
            else:
                import pwd, grp
                try:
                    e = pwd.getpwnam(username); g = grp.getgrgid(e.pw_gid)
                    row("Nom",e.pw_name,C.GR); row("UID",str(e.pw_uid))
                    row("GID",str(e.pw_gid)); row("Groupe",g.gr_name)
                    row("Répertoire",e.pw_dir); row("Shell",e.pw_shell)
                except KeyError: print(f"  {C.RE}✘  Introuvable.{C.R}")

        elif choice == "3":
            section("Utilisateurs du système")
            if IS_WINDOWS:
                out = run("net user")
                users = []
                for line in out.split("\n"):
                    line = line.strip()
                    if (line and not any(x in line for x in
                        ["Comptes d","User accounts","---","La commande","The command",
                         "exécutée","completed"])):
                        users.extend(line.split())
                print(f"  {C.B}{C.CY}Nom d'utilisateur{C.R}")
                print(f"  {C.D}{'─'*35}{C.R}")
                for u in users:
                    print(f"  {C.WH}• {u}{C.R}")
            else:
                import pwd
                real = [e for e in pwd.getpwall() if e.pw_uid >= 1000 and e.pw_name != "nobody"]
                print(f"  {C.B}{C.CY}{'Nom':<20}{'UID':>6}{'GID':>6}  Répertoire{C.R}")
                print(f"  {C.D}{'─'*54}{C.R}")
                for e in real:
                    print(f"  {C.WH}{e.pw_name:<20}{e.pw_uid:>6}{e.pw_gid:>6}  {e.pw_dir}{C.R}")

        elif choice == "4":
            username = input("  Nouveau nom d'utilisateur : ").strip()
            if not username: continue
            if IS_WINDOWS:
                pwd_input = input("  Mot de passe : ").strip()
                cmd_str = f'net user "{username}" "{pwd_input}" /add'
            else:
                cmd_str = f"useradd -m '{username}'"
            r = subprocess.run(cmd_str, shell=True, capture_output=True, text=True)
            if r.returncode == 0:
                print(f"\n  {C.GR}✔  Utilisateur '{username}' créé.{C.R}")
            else:
                print(f"\n  {C.RE}✘  {r.stderr.strip() or r.stdout.strip()}{C.R}")
                print(f"  {C.D}(Droits administrateur requis){C.R}")

        elif choice == "5":
            username = input("  Utilisateur à supprimer : ").strip()
            if not username: continue
            confirm = input(f"  {C.YE}⚠  Confirmer ? [o/N] : {C.R}").strip().lower()
            if confirm not in ("o","oui","y","yes"):
                print(f"  {C.D}Annulé.{C.R}"); continue
            cmd_str = f'net user "{username}" /delete' if IS_WINDOWS else f"userdel -r '{username}'"
            r = subprocess.run(cmd_str, shell=True, capture_output=True, text=True)
            if r.returncode == 0: print(f"\n  {C.GR}✔  Supprimé.{C.R}")
            else:
                print(f"\n  {C.RE}✘  {r.stderr.strip() or r.stdout.strip()}{C.R}")
                print(f"  {C.D}(Droits administrateur requis){C.R}")
        else:
            print(f"  {C.RE}Choix invalide.{C.R}")

# ── D. SAUVEGARDE ─────────────────────────────────────────────────────────────
def module_backup():
    header("SAUVEGARDE ET RESTAURATION")
    import tarfile
    backup_root = os.path.join(os.path.expanduser("~"), "AdminSys_Backups") if IS_WINDOWS else "/backup"

    while True:
        print(f"\n  {C.B}Destination : {C.CY}{backup_root}{C.R}")
        print(f"  {C.CY}1){C.R} Sauvegarder un dossier")
        print(f"  {C.CY}2){C.R} Lister les sauvegardes")
        print(f"  {C.CY}3){C.R} Restaurer une sauvegarde")
        print(f"  {C.CY}4){C.R} Changer la destination")
        print(f"  {C.CY}0){C.R} Retour\n")
        choice = input(f"  {C.B}Votre choix : {C.R}").strip()
        if choice == "0": break

        elif choice == "1":
            src = input("  Dossier à sauvegarder : ").strip().strip('"')
            if not src: continue
            if not os.path.isdir(src):
                print(f"\n  {C.RE}✘  Dossier introuvable : '{src}'{C.R}"); continue
            total_sz = sum(
                os.path.getsize(os.path.join(dp,f))
                for dp,dn,fn in os.walk(src) for f in fn
                if not os.path.islink(os.path.join(dp,f))
            )
            print(f"  {C.D}Source : {bytes_hr(total_sz)}{C.R}")
            try:
                os.makedirs(backup_root, exist_ok=True)
            except PermissionError:
                backup_root = os.path.join(os.path.expanduser("~"), "AdminSys_Backups")
                os.makedirs(backup_root, exist_ok=True)
            ts   = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            name = os.path.basename(src.rstrip("/\\"))
            arc  = os.path.join(backup_root, f"backup_{name}_{ts}.tar.gz")
            print(f"  {C.CY}⟳  Compression...{C.R}", end="", flush=True)
            t0 = time.time()
            try:
                with tarfile.open(arc, "w:gz") as tar:
                    tar.add(src, arcname=name)
                elapsed = time.time()-t0
                sz = os.path.getsize(arc)
                print(f"\r  {C.GR}✔  Terminé en {elapsed:.1f}s{C.R}")
                row("Archive", arc, C.GR); row("Taille", bytes_hr(sz))
                row("Ratio", f"{sz/max(total_sz,1)*100:.1f}%")
            except Exception as e:
                print(f"\n  {C.RE}✘  {e}{C.R}")

        elif choice == "2":
            if not os.path.isdir(backup_root):
                print(f"\n  {C.D}Aucune sauvegarde.{C.R}"); continue
            archives = sorted([f for f in os.listdir(backup_root) if f.endswith(".tar.gz")], reverse=True)
            if not archives: print(f"\n  {C.D}Aucune archive.{C.R}"); continue
            print(f"  {C.B}{C.CY}{'Nom':<44}{'Taille':>9}  Date{C.R}")
            print(f"  {C.D}{'─'*72}{C.R}")
            for a in archives:
                full = os.path.join(backup_root, a)
                sz   = os.path.getsize(full)
                mt   = datetime.datetime.fromtimestamp(os.path.getmtime(full))
                print(f"  {C.WH}{a:<44}{bytes_hr(sz):>9}  {mt.strftime('%Y-%m-%d %H:%M')}{C.R}")

        elif choice == "3":
            arc  = input("  Chemin de l'archive : ").strip().strip('"')
            if not arc or not os.path.exists(arc):
                print(f"\n  {C.RE}✘  Archive introuvable.{C.R}"); continue
            dest = input("  Destination (vide = ~/AdminSys_Restore) : ").strip().strip('"') \
                   or os.path.join(os.path.expanduser("~"), "AdminSys_Restore")
            try:
                os.makedirs(dest, exist_ok=True)
                with tarfile.open(arc, "r:gz") as tar: tar.extractall(dest)
                print(f"\n  {C.GR}✔  Restauré dans '{dest}'.{C.R}")
            except Exception as e:
                print(f"\n  {C.RE}✘  {e}{C.R}")

        elif choice == "4":
            new = input("  Nouveau chemin : ").strip().strip('"')
            if new: backup_root = new; print(f"  {C.GR}✔  Mise à jour : {backup_root}{C.R}")
        else:
            print(f"  {C.RE}Choix invalide.{C.R}")

# ── E. SÉCURITÉ ───────────────────────────────────────────────────────────────
def module_security():
    header("SÉCURITÉ SYSTÈME")

    section("Utilisateurs actuellement connectés")
    try:
        users = psutil.users()
        if users:
            print(f"  {C.B}{C.CY}{'Utilisateur':<16}{'Terminal':<14}{'Depuis':<22}{'Hôte'}{C.R}")
            print(f"  {C.D}{'─'*62}{C.R}")
            for u in users:
                since = datetime.datetime.fromtimestamp(u.started).strftime("%Y-%m-%d %H:%M")
                host  = u.host[:18] if u.host else "local"
                print(f"  {C.GR}{u.name:<16}{C.R}{(u.terminal or '—'):<14}{since:<22}{C.D}{host}{C.R}")
        else:
            print(f"  {C.D}Aucune session utilisateur active détectée.{C.R}")
    except Exception as e:
        print(f"  {C.RE}Erreur : {e}{C.R}")

    section("Connexions réseau actives (RÉELLES)")
    try:
        conns  = psutil.net_connections(kind="inet")
        listen = [c for c in conns if c.status == "LISTEN"]
        estab  = [c for c in conns if c.status == "ESTABLISHED"]
        row("Ports en écoute",   str(len(listen)), C.YE)
        row("Connexions établies", str(len(estab)), C.GR)
        row("Total connexions",  str(len(conns)))
        if listen:
            print(f"\n  {C.B}{C.CY}{'Port':>8}  {'Adresse':<24}{'PID':>7}  Processus{C.R}")
            print(f"  {C.D}{'─'*54}{C.R}")
            seen = set()
            for c in sorted(listen, key=lambda x: x.laddr.port if x.laddr else 0)[:12]:
                if c.laddr and c.laddr.port not in seen:
                    seen.add(c.laddr.port)
                    try:    pname = psutil.Process(c.pid).name() if c.pid else "—"
                    except: pname = "—"
                    addr = f"{c.laddr.ip}:{c.laddr.port}"
                    print(f"  {C.GR}{c.laddr.port:>8}{C.R}  {addr:<24}{c.pid or 0:>7}  {C.D}{pname}{C.R}")
    except psutil.AccessDenied:
        print(f"  {C.D}Accès limité — relancez en administrateur pour plus de détails.{C.R}")
    except Exception as e:
        print(f"  {C.D}Non disponible : {e}{C.R}")

    section("Dernières connexions / sessions")
    if IS_WINDOWS:
        ps_cmd = (
            "Get-WinEvent -LogName Security -MaxEvents 8 "
            "-FilterXPath \"*[System[EventID=4624]]\" "
            "| Select-Object TimeCreated,@{N='User';E={$_.Properties[5].Value}} "
            "| Format-Table -AutoSize"
        )
        out = run(["powershell","-NoProfile","-Command",ps_cmd], shell=False)
        if out and len(out.strip()) > 15:
            for line in out.split("\n")[:12]:
                if line.strip(): print(f"  {C.WH}{line}{C.R}")
        else:
            print(f"  {C.D}Journal sécurité non accessible.")
            print(f"  Conseil : Observateur d'événements → Sécurité → EventID 4624{C.R}")
    else:
        out = run("last -n 10 2>/dev/null")
        if out:
            for line in out.split("\n")[:10]:
                if line.strip():
                    clr = C.MA if "reboot" in line else C.WH
                    print(f"  {clr}{line}{C.R}")
        else:
            print(f"  {C.D}Données 'last' non disponibles.{C.R}")

    section("Tentatives de connexion échouées")
    if IS_WINDOWS:
        ps_cmd = (
            "Get-WinEvent -LogName Security -MaxEvents 20 "
            "-FilterXPath \"*[System[EventID=4625]]\" "
            "| Select-Object TimeCreated,"
            "@{N='User';E={$_.Properties[5].Value}},"
            "@{N='IP';E={$_.Properties[19].Value}} "
            "| Format-Table -AutoSize"
        )
        out = run(["powershell","-NoProfile","-Command",ps_cmd], shell=False)
        if out and len(out.strip()) > 15:
            for line in out.split("\n")[:15]:
                if line.strip(): print(f"  {C.RE}⚠  {line}{C.R}")
        else:
            print(f"  {C.GR}✔  Aucune tentative échouée récente détectée.{C.R}")
            print(f"  {C.D}(EventID 4625 — nécessite droits admin pour lire le journal){C.R}")
    else:
        found = False
        for src in [
            "journalctl -u ssh --since='24h ago' --no-pager 2>/dev/null | grep -i 'fail\\|invalid' | tail -8",
            "grep -i 'failed\\|invalid' /var/log/auth.log 2>/dev/null | tail -8",
            "grep -i 'failed\\|invalid' /var/log/secure 2>/dev/null | tail -8",
        ]:
            out = run(src)
            if out:
                count = 0
                for line in out.split("\n"):
                    if line.strip():
                        print(f"  {C.RE}⚠  {line[:76]}{C.R}"); count += 1
                print(f"\n  {C.YE}→ {count} tentative(s) détectée(s){C.R}")
                found = True; break
        if not found:
            print(f"  {C.GR}✔  Aucune tentative échouée (ou logs inaccessibles).{C.R}")

    section("Processus à haute consommation CPU (> 80%)")
    suspects = []
    for p in psutil.process_iter(["pid","name","username","cpu_percent"]):
        try:
            if (p.info.get("cpu_percent") or 0) > 80: suspects.append(p.info)
        except Exception: pass
    if suspects:
        for p in suspects:
            print(f"  {C.RE}⚠  PID {p.get('pid',0)}  {(p.get('name') or '?'):<25}  "
                  f"{p.get('cpu_percent',0):.1f}%  {p.get('username','?')}{C.R}")
    else:
        print(f"  {C.GR}✔  Aucun processus suspect détecté.{C.R}")
    print()

# ── POINT D'ENTRÉE ────────────────────────────────────────────────────────────
MODULES = {"system":module_system,"monitor":module_monitor,"users":module_users,
           "backup":module_backup,"security":module_security}

def usage():
    print(f"\n{C.CY}Usage :{C.R}  python3 admin_tool.py <module>\n")
    for k in MODULES: print(f"  {C.CY}{k}{C.R}")
    print()

if __name__ == "__main__":
    if len(sys.argv) < 2: usage(); sys.exit(1)
    name = sys.argv[1].lower()
    if name not in MODULES:
        print(f"\n{C.RE}✘  Module inconnu : '{name}'{C.R}"); usage(); sys.exit(1)
    try:
        MODULES[name]()
    except KeyboardInterrupt:
        print(f"\n\n  {C.YE}Interruption.{C.R}\n"); sys.exit(0)
