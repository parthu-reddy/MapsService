//go:build darwin && cgo
#include <CoreServices/CoreServices.h>
#include <stdatomic.h>
extern void maps_build_event(char *path);
static atomic_int stopped = 0;
static void changed(ConstFSEventStreamRef stream, void *info, size_t count, void *paths, const FSEventStreamEventFlags flags[], const FSEventStreamEventId ids[]) {
    char **names = paths;
    for (size_t i=0; i<count; i++) maps_build_event(names[i]);
}
void maps_stop_build_watch(void) { atomic_store(&stopped,1); }
int maps_watch_builds(const char *root) {
    atomic_store(&stopped,0);
    CFStringRef path=CFStringCreateWithCString(NULL,root,kCFStringEncodingUTF8);
    if (!path) return 1;
    CFArrayRef paths=CFArrayCreate(NULL,(const void **)&path,1,&kCFTypeArrayCallBacks);
    FSEventStreamRef stream=FSEventStreamCreate(NULL,changed,NULL,paths,kFSEventStreamEventIdSinceNow,0.2,kFSEventStreamCreateFlagFileEvents|kFSEventStreamCreateFlagNoDefer);
    CFRelease(paths);CFRelease(path);
    if (!stream) return 2;
    FSEventStreamScheduleWithRunLoop(stream,CFRunLoopGetCurrent(),kCFRunLoopDefaultMode);
    if (!FSEventStreamStart(stream)){FSEventStreamInvalidate(stream);FSEventStreamRelease(stream);return 3;}
    while (!atomic_load(&stopped)) CFRunLoopRunInMode(kCFRunLoopDefaultMode,1.0,false);
    FSEventStreamStop(stream);FSEventStreamInvalidate(stream);FSEventStreamRelease(stream);
    return 0;
}
