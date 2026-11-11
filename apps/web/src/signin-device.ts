// Coarse display information only. Never retain or send the raw User-Agent,
// model, version, locale, screen details or a persistent device identifier.
export function signInDevice(userAgent:string){
 const ua=userAgent.slice(0,512);
 const os=/Android/i.test(ua)?'Android':/iPhone|iPad|iPod/i.test(ua)?'iOS':/Windows/i.test(ua)?'Windows':/Macintosh|Mac OS X/i.test(ua)?'macOS':/Linux/i.test(ua)?'Linux':'Other OS';
 const browser=/Edg\/|EdgiOS\/|EdgA\//i.test(ua)?'Edge':/OPR\//i.test(ua)?'Opera':/Firefox\/|FxiOS\//i.test(ua)?'Firefox':/Chrome\/|CriOS\//i.test(ua)?'Chrome':/Safari\//i.test(ua)?'Safari':'Other browser';
 return {device_info:`Maps · ${browser} on ${os}`,os,browser};
}
