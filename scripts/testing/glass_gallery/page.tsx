// The page glass_gallery.mjs photographs and drives: every kit component over a stand-in map painted in the real style
// colours. It is a test fixture, not a Maps screen.
import { Bike, Car, Copy, Footprints, Layers, LocateFixed, MapPin, Navigation, Search, Star } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import * as kit from '@labouffe/ui';

declare const COLOURS: { land: string; water: string; road: string; major: string; building: string; ground: string };
const { Chip, ChipRow, ContextMenu, IconButton, SearchField, SegmentedControl, Sheet, Switch, ToastRegion } = kit;
const PLACES = ['Cubbon Park', 'Cubbon Road', 'Cubbonpet'];
const KINDS = ['Restaurants', 'Cafes', 'Fuel', 'Hospitals', 'Parking', 'Hotels'];
const query = new URLSearchParams(location.search);

function Map({ onMenu }: { onMenu: (at: { x: number; y: number }) => void }) {
  const roads = Array.from({ length: 9 }, (_, i) => i);
  return (
    <svg width="100%" height="100%" viewBox="0 0 900 900" preserveAspectRatio="xMidYMid slice" style={{ position: 'fixed', inset: 0 }} aria-hidden="true"
      onContextMenu={(event) => { event.preventDefault(); onMenu({ x: event.clientX, y: event.clientY }); }}>
      <rect width="900" height="900" fill={COLOURS.ground} />
      <path d="M0 90 H420 V400 H0Z M560 520 H900 V900 H560Z" fill={COLOURS.land} />
      <path d="M0 640 C200 560 260 760 480 700 S760 420 900 470 V330 C740 300 640 620 440 610 S180 480 0 540Z" fill={COLOURS.water} />
      {roads.map((i) => <path key={i} d={`M${i * 110} 0 L${i * 110 - 60} 900 M0 ${i * 110} H900`} stroke={COLOURS.road} strokeWidth="7" />)}
      <path d="M0 210 C300 180 420 330 900 250 M330 0 C300 300 520 500 450 900" stroke={COLOURS.major} strokeWidth="13" fill="none" />
      {roads.map((i) => <rect key={i} x={40 + i * 95} y={(i * 173) % 820} width="46" height="34" fill={COLOURS.building} />)}
    </svg>
  );
}

function App() {
  const [detent, setDetent] = useState<'peek' | 'half' | 'full'>((query.get('detent') as 'half') ?? 'half');
  const [height, setHeight] = useState(0);
  const [wide, setWide] = useState(innerWidth >= 768);
  useEffect(() => {
    const onResize = () => setWide(innerWidth >= 768);
    addEventListener('resize', onResize);
    return () => removeEventListener('resize', onResize);
  }, []);
  const [text, setText] = useState('');
  const [log, setLog] = useState<string[]>([]);
  const say = (line: string) => setLog((lines) => [...lines, line]);
  const [mode, setMode] = useState('drive');
  const [kinds, setKinds] = useState(['Cafes']);
  const [layers, setLayers] = useState(true);
  const [traffic, setTraffic] = useState(true);
  const [menu, setMenu] = useState<{ x: number; y: number } | null>(null);
  const closeMenu = useCallback(() => setMenu(null), []);
  const matches = PLACES.filter((place) => text && place.toLowerCase().includes(text.toLowerCase()));
  return (
    <>
      <Map onMenu={setMenu} />
      <output id="log" hidden>{log.join('|')}</output>
      <div style={{ position: 'fixed', top: 16, left: 16, zIndex: wide ? 40 : 20, width: wide ? 380 : 'calc(100% - 32px)' }}>
        <SearchField label="Search maps" placeholder="Search maps" optionsLabel="Places" value={text} onChange={setText}
          leading={<Search size={18} aria-hidden="true" />}
          options={matches.map((place) => ({ id: place, group: 'Places', content: <><MapPin size={16} aria-hidden="true" />{place}</> }))}
          onSelect={(id) => { say(`select ${id}`); setText(id); }} onSubmit={(value) => say(`submit ${value}`)} />
      </div>
      <div style={{ position: 'fixed', right: 16, top: 84, display: 'grid', gap: 12 }}>
        <IconButton label="Layers" pressed={layers} onClick={() => setLayers(!layers)}><Layers size={20} /></IconButton>
        <IconButton label="My location" size={48}><LocateFixed size={20} /></IconButton>
        <IconButton label="Directions" disabled><Navigation size={20} /></IconButton>
      </div>
      <ContextMenu open={menu !== null} at={menu ?? { x: 0, y: 0 }} label="Map actions" onClose={closeMenu} items={[
        { id: 'to', label: 'Directions to here', icon: <Navigation size={16} />, onSelect: () => say('to') },
        { id: 'save', label: 'Save place', icon: <Star size={16} />, disabled: true, onSelect: () => say('save') },
        { id: 'copy', label: 'Copy coordinates', icon: <Copy size={16} />, onSelect: () => say('copy') },
        { id: 'remove', label: 'Remove pin', danger: true, onSelect: () => say('remove') },
      ]} />
      <ToastRegion toasts={query.has('toast') ? [{ id: 't', type: 'success', message: 'Saved to Favourites' }] : []} />
      <output id="height" hidden>{height}</output>
      <Sheet
        label="Place"
        placement={wide ? 'floating-start' : 'bottom'}
        offsetTop={84}
        detent={detent}
        onDetentChange={setDetent}
        onHeightChange={setHeight}
        header={<div className="px-4 pb-3" style={wide ? { paddingTop: 16 } : undefined}>
          <h2 style={{ fontSize: 20, fontWeight: 700 }}>Cubbon Park</h2>
          <p style={{ color: 'var(--color-ink-2)', fontSize: 14 }}>Park · Bengaluru 560001</p>
        </div>}
      >
        <div className="px-4" style={{ display: "grid", gap: 12, paddingTop: 12 }}>
          <SegmentedControl label="Travel mode" value={mode} onChange={setMode} options={[
            { value: 'drive', label: 'Drive', icon: <Car size={16} /> }, { value: 'ride', label: 'Ride', icon: <Bike size={16} /> },
            { value: 'walk', label: 'Walk', icon: <Footprints size={16} /> }]} />
          <ChipRow label="Nearby">
            {KINDS.map((kind) => <Chip key={kind} pressed={kinds.includes(kind)}
              onClick={() => setKinds(kinds.includes(kind) ? kinds.filter((k) => k !== kind) : [...kinds, kind])}>{kind}</Chip>)}
          </ChipRow>
          <Switch label="Traffic" checked={traffic} onChange={setTraffic}>Traffic</Switch>
        </div>
        <ul className="p-4" id="rows">
          {Array.from({ length: wide ? 3 : 30 }, (_, i) => (
            <li key={i} className="py-3" style={{ borderBottom: '1px solid var(--color-paper-line)' }}>Row {i + 1}</li>
          ))}
        </ul>
      </Sheet>
    </>
  );
}

document.documentElement.classList.toggle('dark', query.get('theme') === 'dark');
createRoot(document.getElementById('root')!).render(<App />);
