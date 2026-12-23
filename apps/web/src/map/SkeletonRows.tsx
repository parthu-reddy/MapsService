import {Skeleton} from '@labouffe/ui';

/** Holds the place of an answer that is on its way. The status beside it says so in words. */
export function SkeletonRows(){return <div className="skeleton-rows" aria-hidden="true"><Skeleton/><Skeleton/><Skeleton/></div>;}
