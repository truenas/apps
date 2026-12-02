# BackupZit

[BackupZit](https://github.com/Max-Zit/backupzit) is a self-hosted backup server. Its web console manages backups of
Windows, Linux and macOS computers (files and whole disks), Proxmox VE, VMware ESXi and Hyper-V virtual machines,
SQL Server, PostgreSQL and MySQL databases, NAS shares and Microsoft 365, onto SFTP, S3, SMB, Azure or local storage,
deduplicated and encrypted.

This app runs the console and its PostgreSQL database. The computers that are backed up still get the BackupZit
agent installed on them; they enroll with the console on its port (the same port as the web console), so set the
public URL to the address the agents can reach.

Sign in as **admin** with the admin password set during the installation (it is used when the console starts for
the first time; change it later in the console).

Documentation: https://backupzit.com/ and the user guide inside the console.
