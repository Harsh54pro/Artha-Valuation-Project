"""Starts the hosted site. Hosts attach storage that only the system user may write to, so the folder is handed over first and the site then runs without those rights."""
import os

if os.getuid() == 0:
    import pwd
    user, folder = pwd.getpwnam('artha'), os.environ['ARTHA_DATA']
    os.makedirs(folder, exist_ok=True)
    for place, _, files in os.walk(folder):
        for path in (place, *(os.path.join(place, f) for f in files)): os.chown(path, user.pw_uid, user.pw_gid, follow_symlinks=False)
    os.setgroups([]); os.setgid(user.pw_gid); os.setuid(user.pw_uid)
    os.environ['HOME'] = folder

from artha.serve import main  # after the rights are given up

main()
