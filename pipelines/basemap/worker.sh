#!/bin/sh
# No network or source mutation. Preserve worker exit status after measurement.
java -cp @/app/jib-classpath-file /profile/MapsProfile.java "$@"
basemap_exit=$?
cat /sys/fs/cgroup/memory.peak > /output/memory.peak
du -sk /work > /output/scratch-kib.txt
exit "$basemap_exit"
