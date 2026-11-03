import {test,expect,openEditor,read,multipart,chooseRing,drawRing,tapMap,screenPoint,expectDrawnRing,expectMapFill,withoutRevision,detailZoom,outer,hole,second,newHole,newPart} from './fixtures';

test('P02-T004 polygon reload retains exact hole, metadata and stable identities',async({page})=>{
  const before=await openEditor(page);expect(before.feature.geometry).toEqual({type:'Polygon',coordinates:[outer,hole]});
  await page.getByRole('button',{name:'Save and reload revision'}).click();expect(await read(page)).toEqual(before);
  await expect(page.locator('#history')).toHaveText('Undo 0 / Redo 0');
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(await read(page)).toEqual(before);
});

test('P02-T005 isolated midpoint and vertex editing retain untouched components and identities',async({page})=>{
  await openEditor(page);const before=await multipart(page);await chooseRing(page,'Part 2 · outer 0');
  await page.getByRole('button',{name:'Insert midpoint after vertex'}).click();const inserted=await read(page);
  expect(inserted.feature.geometry.coordinates).toEqual([[outer,hole],[[second[0],[77.615,12.97],...second.slice(1)]]]);
  expect(inserted.parts).toEqual(before.parts);expect(inserted.feature.properties).toEqual(before.feature.properties);
  await page.getByLabel('Vertex',{exact:true}).selectOption({label:'Vertex 2'});
  await page.getByLabel('Longitude',{exact:true}).fill('77.6155');await page.getByLabel('Latitude',{exact:true}).fill('12.971');
  await page.getByRole('button',{name:'Apply coordinate'}).click();const edited=await read(page);
  expect(edited.feature.geometry.coordinates[1][0][1]).toEqual([77.6155,12.971]);expect(edited.feature.geometry.coordinates[0]).toEqual([outer,hole]);
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(inserted));
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(before));
  await page.getByRole('button',{name:'Redo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(inserted));
});

test('P02-T004 draw a targeted new hole, undo redo and reload exact component identities',async({page,isMobile})=>{
  await openEditor(page);const before=await multipart(page);
  await detailZoom(page,isMobile);
  await expectMapFill(page,[77.612,12.9732],true);await expectMapFill(page,[77.598,12.976],false);
  await page.getByLabel('Part receiving a new hole').selectOption({label:'Part 2'});
  await page.getByRole('button',{name:'Draw hole',exact:true}).click();await drawRing(page,newHole,isMobile);
  await expect(page.getByRole('status')).toHaveText('New hole committed with stable identity');const after=await read(page);
  expect(after.feature.geometry.coordinates[0]).toEqual([outer,hole]);expect(after.feature.geometry.coordinates[1][0]).toEqual(second);await expectDrawnRing(page,after.feature.geometry.coordinates[1][1],newHole);
  expect(after.parts[0]).toEqual(before.parts[0]);expect(after.parts[1].outerRingId).toBe(before.parts[1].outerRingId);expect(after.parts[1].holeRingIds).toHaveLength(1);
  // Keep the positive-control point clear of the top-right navigation overlay
  // in the narrow iPhone viewport, while still inside the selected component.
  await expectMapFill(page,[77.612,12.9732],false);await expectMapFill(page,[77.6115,12.977],true);
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(before));
  await expectMapFill(page,[77.612,12.9732],true);
  await page.getByRole('button',{name:'Redo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(after));
  await expectMapFill(page,[77.612,12.9732],false);
  const saved=await read(page);await page.getByRole('button',{name:'Save and reload revision'}).click();expect(await read(page)).toEqual(saved);
});

test('P02-T005 draw and remove a disconnected part with whole-document history',async({page,isMobile})=>{
  await openEditor(page);const before=await multipart(page);await detailZoom(page,isMobile);await page.getByRole('button',{name:'Draw new part',exact:true}).click();await drawRing(page,newPart,isMobile);
  await expect(page.getByRole('status')).toHaveText('New part committed with stable identity');const added=await read(page);
  expect(added.feature.geometry.coordinates.slice(0,2)).toEqual([[outer,hole],[second]]);await expectDrawnRing(page,added.feature.geometry.coordinates[2][0],newPart);expect(added.parts.slice(0,2)).toEqual(before.parts);
  await chooseRing(page,'Part 3 · outer 0');await page.getByRole('button',{name:'Remove hole or part'}).click();
  expect(withoutRevision(await read(page))).toEqual(withoutRevision(before));
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(added));
  await chooseRing(page,'Part 1 · hole 1');await page.getByRole('button',{name:'Remove hole or part'}).click();const removedHole=await read(page);
  expect(removedHole.feature.geometry.coordinates[0]).toEqual([outer]);expect(removedHole.parts[1]).toEqual(added.parts[1]);
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(added));
});

test('P02-T006 unfinished drawing survives style changes and Escape or Cancel leaves no revision',async({page,isMobile})=>{
  const before=await openEditor(page);await detailZoom(page,isMobile);await page.getByRole('button',{name:'Draw new part',exact:true}).click();
  await tapMap(page,newPart[0],isMobile);await tapMap(page,newPart[1],isMobile);
  await page.getByRole('button',{name:'Switch style'}).click();expect(await read(page)).toEqual(before);
  await tapMap(page,newPart[2],isMobile);await tapMap(page,newPart[3],isMobile);await tapMap(page,newPart[0],isMobile);
  await expect(page.getByRole('status')).toHaveText('New part committed with stable identity');const committed=await read(page);expect(committed.parts).toHaveLength(2);
  await page.getByRole('button',{name:'Draw new part',exact:true}).click();await tapMap(page,[77.607,12.971],isMobile);await tapMap(page,[77.608,12.972],isMobile);
  await page.getByRole('button',{name:'Cancel drawing'}).click();expect(await read(page)).toEqual(committed);
  await page.getByRole('button',{name:'Draw new part',exact:true}).click();await tapMap(page,[77.607,12.971],isMobile);await page.keyboard.press('Escape');expect(await read(page)).toEqual(committed);
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(before));
});

test('P02-T004 invalid outside hole and last-part removal preserve revision and history',async({page,isMobile})=>{
  const before=await openEditor(page);await detailZoom(page,isMobile);await page.getByRole('button',{name:'Remove hole or part'}).click();
  await expect(page.getByRole('status')).toContainText('Cannot remove the last part');expect(await read(page)).toEqual(before);
  await page.getByRole('button',{name:'Draw hole',exact:true}).click();await drawRing(page,newPart,isMobile);
  await expect(page.getByRole('status')).toContainText('Hole must be strictly inside');expect(await read(page)).toEqual(before);
  await expect(page.locator('#history')).toHaveText('Undo 0 / Redo 0');
});

test('P02-T005 native drag and midpoint editing remain usable after a style change',async({page,isMobile})=>{
  test.skip(isMobile,'Pointer drag cell; mobile touch alternatives covered separately and physical touch remains open');
  await openEditor(page);const before=await multipart(page);await chooseRing(page,'Part 2 · outer 0');await page.getByRole('button',{name:'Select ring on map'}).click();
  const from=await screenPoint(page,second[0]),to=await screenPoint(page,[77.6105,12.9705]);
  await page.mouse.move(from.x,from.y);await page.mouse.down();await page.mouse.move(to.x,to.y,{steps:8});await page.mouse.up();
  await expect(page.getByRole('status')).toHaveText('Edit committed; holes, parts and identities retained');const dragged=await read(page);
  expect(dragged.feature.geometry.coordinates[1][0][0][0]).toBeCloseTo(77.6105,5);expect(dragged.feature.geometry.coordinates[0]).toEqual([outer,hole]);expect(dragged.parts).toEqual(before.parts);
  await page.getByRole('button',{name:'Switch style'}).click();expect(await read(page)).toEqual(dragged);
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(before));
});

test('P02-T007 keyboard form and history shortcuts edit only the selected hole',async({page})=>{
  const before=await openEditor(page);await chooseRing(page,'Part 1 · hole 1');
  await page.getByLabel('Longitude',{exact:true}).focus();await page.keyboard.press('ControlOrMeta+A');await page.keyboard.type('77.595');
  await page.keyboard.press('Tab');await page.keyboard.press('ControlOrMeta+A');await page.keyboard.type('12.975');await page.keyboard.press('Enter');
  const edited=await read(page);expect(edited.feature.geometry.coordinates[1][0]).toEqual([77.595,12.975]);expect(edited.feature.geometry.coordinates[1].at(-1)).toEqual([77.595,12.975]);expect(edited.parts).toEqual(before.parts);
  await page.getByRole('button',{name:'Undo',exact:true}).focus();await page.keyboard.press('ControlOrMeta+z');expect(withoutRevision(await read(page))).toEqual(withoutRevision(before));
  await page.keyboard.press('ControlOrMeta+Shift+z');expect(withoutRevision(await read(page))).toEqual(withoutRevision(edited));
});

test('P02-T007 range empty and minimum-triangle rejection leave canonical state intact',async({page})=>{
  const before=await openEditor(page);await page.getByLabel('Longitude',{exact:true}).fill('181');await page.getByRole('button',{name:'Apply coordinate'}).click();expect(await read(page)).toEqual(before);
  expect(await page.getByLabel('Longitude',{exact:true}).evaluate((e:HTMLInputElement)=>e.validity.rangeOverflow)).toBe(true);
  await page.getByLabel('Longitude',{exact:true}).fill('');await page.getByRole('button',{name:'Apply coordinate'}).click();expect(await read(page)).toEqual(before);
  const beforeMulti=await multipart(page);await chooseRing(page,'Part 2 · outer 0');await page.getByRole('button',{name:'Remove selected vertex'}).click();const triangle=await read(page);expect(triangle.feature.geometry.coordinates[1][0]).toHaveLength(4);
  await page.getByRole('button',{name:'Remove selected vertex'}).click();await expect(page.getByRole('status')).toContainText('three vertices');expect(await read(page)).toEqual(triangle);
  await page.getByRole('button',{name:'Undo',exact:true}).click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(beforeMulti));
});

test('P02-T007 responsive touch-target alternatives work without horizontal overflow',async({page,isMobile})=>{
  await openEditor(page);const before=await multipart(page);await chooseRing(page,'Part 2 · outer 0');
  const add=page.getByRole('button',{name:'Insert midpoint after vertex'}),remove=page.getByRole('button',{name:'Remove selected vertex'});
  if(isMobile)await add.tap();else await add.click();const inserted=await read(page);expect(inserted.feature.geometry.coordinates[1][0]).toHaveLength(6);
  await page.getByLabel('Vertex',{exact:true}).selectOption({label:'Vertex 2'});if(isMobile)await remove.tap();else await remove.click();expect(withoutRevision(await read(page))).toEqual(withoutRevision(before));
  const metrics=await page.evaluate(()=>({viewport:innerWidth,document:document.documentElement.scrollWidth,map:document.querySelector('#map')!.getBoundingClientRect().toJSON(),buttons:[...document.querySelectorAll('aside button')].filter(b=>!(b as HTMLElement).hidden).map(b=>b.getBoundingClientRect().height)}));
  expect(metrics.document).toBeLessThanOrEqual(metrics.viewport);expect(metrics.map.width).toBeGreaterThanOrEqual(isMobile?300:500);expect(metrics.map.height).toBeGreaterThanOrEqual(280);expect(metrics.buttons.every(h=>h>=44)).toBe(true);
});
