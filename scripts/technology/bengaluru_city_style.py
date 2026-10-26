"""Matching local MapLibre style for the versioned regional preview profile."""


def style(tile_origin='http://127.0.0.1:8801', viewer_origin='http://127.0.0.1:8800'):
    stack = ['Noto Sans Regular', 'Noto Sans Kannada Regular', 'Noto Sans Devanagari Regular']
    name = ['coalesce', ['get', 'name_en'], ['get', 'name']]
    major = ['in', ['get', 'class'], ['literal', ['motorway','trunk','primary','secondary','tertiary','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link']]]
    source = dict(type='vector', tiles=[tile_origin+'/bengaluru/{z}/{x}/{y}'], minzoom=8, maxzoom=14,
                  bounds=[77.30,12.65,77.95,13.35], attribution='© OpenStreetMap contributors · <a href="https://www.openstreetmap.org/copyright">ODbL</a>')
    def layer(id, type, src, **kw):
        return dict(id=id,type=type,source='city',**{'source-layer':src},**kw)
    def label(id, src, zoom, size, **layout):
        return layer(id,'symbol',src,minzoom=zoom,filter=['any',['has','name'],['has','name_en']],layout={
            'text-field':name,'text-font':stack,'text-size':size,'text-max-width':9,'text-padding':4,**layout},
            paint={'text-color':'#3a4c42','text-halo-color':'#fffefa','text-halo-width':1.5})
    return dict(version=8,name='Bengaluru and surroundings',glyphs=tile_origin+'/font/{fontstack}/{range}',
        **{'font-faces':{name:viewer_origin+'/fonts/'+file for name,file in zip(stack,['NotoSans-Regular.ttf','NotoSansKannada-Regular.ttf','NotoSansDevanagari-Regular.ttf'])}},
        sources={'city':source},layers=[
            dict(id='background',type='background',paint={'background-color':'#f3f1e9'}),
            layer('land','fill','land',paint={'fill-color':['match',['get','class'],['park','garden','wood','forest','grass','grassland','recreation_ground','golf_course','pitch'],'#c5dcb4',['industrial','commercial'],'#e7e1d5','#e5e8d7'],'fill-opacity':0.8}),
            layer('water','fill','water',paint={'fill-color':'#a0cfdc'}),
            layer('waterways','line','waterways',paint={'line-color':'#9ac9d5','line-width':['interpolate',['linear'],['zoom'],10,0.5,16,3]}),
            layer('buildings','fill','buildings',minzoom=13,paint={'fill-color':'#b9afa1','fill-outline-color':'#958a7c','fill-opacity':0.88}),
            layer('address-areas','fill','addresses',minzoom=15.5,filter=['==',['geometry-type'],'Polygon'],paint={'fill-color':'#6a9180','fill-opacity':0.12}),
            layer('local-roads-casing','line','roads',minzoom=13,filter=['!',major],layout={'line-join':'round','line-cap':'round'},paint={'line-color':'#c5bdad','line-width':['interpolate',['linear'],['zoom'],13,1.3,16,5,20,17]}),
            layer('local-roads','line','roads',minzoom=13,filter=['!',major],layout={'line-join':'round','line-cap':'round'},paint={'line-color':'#fffef9','line-width':['interpolate',['linear'],['zoom'],13,0.8,16,3.5,20,13]}),
            layer('roads-casing','line','roads',filter=major,layout={'line-join':'round','line-cap':'round'},paint={'line-color':'#c5bdad','line-width':['interpolate',['linear'],['zoom'],8,0.7,12,2.0,16,7,20,22]}),
            layer('roads','line','roads',filter=major,layout={'line-join':'round','line-cap':'round'},paint={'line-color':['match',['get','class'],['motorway','trunk','primary'],'#f4ce81',['secondary','tertiary'],'#fbdfac','#fffef9'],'line-width':['interpolate',['linear'],['zoom'],8,0.4,12,1.3,16,5,20,17]}),
            label('road-labels','roads',12,['interpolate',['linear'],['zoom'],12,10,17,13],**{'symbol-placement':'line','text-max-angle':35}),
            label('place-labels','places',8,['match',['get','class'],['city','town'],16,['suburb','quarter'],13,11],**{'text-transform':'none'}),
            label('poi-labels','pois',15,11,**{'text-offset':[0,0.7]}),
            label('building-labels','buildings',15.5,11,**{'text-max-width':10,'text-padding':2}),
            layer('address-points','circle','addresses',minzoom=16,filter=['==',['geometry-type'],'Point'],paint={'circle-radius':3.5,'circle-color':'#336f61','circle-stroke-width':1,'circle-stroke-color':'#fffefa'}),
            layer('address-numbers','symbol','addresses',minzoom=17,filter=['has','addr:housenumber'],layout={'text-field':['get','addr:housenumber'],'text-font':stack,'text-size':10,'text-offset':[0,1.1],'text-padding':3},paint={'text-color':'#405c4d','text-halo-color':'#fffefa','text-halo-width':1.5}),
        ])
