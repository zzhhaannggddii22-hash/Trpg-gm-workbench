@echo off
echo This adds a Windows Firewall inbound rule for TCP 8787 on Private networks only.
echo Run this file as Administrator if Windows blocks LAN access.
powershell -NoProfile -Command "New-NetFirewallRule -DisplayName 'TRPG Agent P0 8787' -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8787 -Profile Private -ErrorAction SilentlyContinue"
pause
