// A one-shot fix is useful only with declared age and uncertainty. Never turn
// absent/invalid platform fields into an apparently precise map location.
export function locationFix(position:GeolocationPosition,now=Date.now()){
 const {longitude,latitude,accuracy}=position.coords,age=now-position.timestamp;
 if(![longitude,latitude,accuracy,position.timestamp].every(Number.isFinite)||Math.abs(longitude)>180||Math.abs(latitude)>90||accuracy<0)throw Error('Location was invalid. Pick coordinates instead.');
 if(age>30000||age< -5000)throw Error('Location is stale. Request a fresh fix or pick coordinates.');
 if(accuracy>1000)throw Error('Location uncertainty exceeds 1000 m. Pick coordinates or request a more accurate fix.');
 return {point:[longitude,latitude] as [number,number],message:`Location shown in this tab: ±${Math.ceil(accuracy)} m, ${Math.max(0,Math.floor(age/1000))} s old at receipt. View sharing is paused to protect your location.`};
}
/** Why a fix cannot be shown on this map, or null when it can. */
export function outsideCoverage([lon,lat]:[number,number],isCountry:boolean,bounds:{contains(point:[number,number]):boolean}|null|undefined):string|null{
 if(isCountry)return lon<67||lon>99||lat<5||lat>38?'Your location is outside this India basemap extract and cannot be shown here. View sharing remains paused.':null;
 return bounds?.contains([lon,lat])===false?'Your location is outside this preview’s Bengaluru map coverage and cannot be shown here. You can still browse and pick coordinates. View sharing remains paused.':null;
}
