docker container remove nomitron5
docker run -it --name nomitron5 -v /home/wolfie/data/Universe/WTW-Station/ships/Nomitron5/data:/usr/src/app -d nomitron5.pydi
docker update --restart always nomitron5