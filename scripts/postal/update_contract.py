#!/usr/bin/env python3
"""Add the W01 public postal response contract without rewriting other paths."""
from pathlib import Path
import copy,json
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'contracts/openapi/maps-v1.json';d=json.loads(p.read_text());schemas=d['components']['schemas']
def ref(name):return {'$ref':'#/components/schemas/'+name}
def obj(props):return dict(type='object',additionalProperties=False,properties=props,required=list(props))
def text():return {'type':'string'}
def boolean():return {'type':'boolean'}
def array(item):return dict(type='array',items=item,maxItems=128)
def string_enum(*args):return dict(type='string',enum=list(args))
nullable_date={'type':['string','null']}
release_id={'type':'string','pattern':'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'}
code={'type':'string','pattern':'^[0-9]{6}$'}
schemas['PostalSource']=obj(dict(role=string_enum('directory','boundaries','coverage'),source_id=text(),sha256={'type':'string','pattern':'^[a-f0-9]{64}$'},effective_at=nullable_date,acquired_at=nullable_date))
schemas['PostalRelease']=obj(dict(release_id=release_id,country_iso={'const':'IN'},source_kind=string_enum('synthetic','admitted'),directory_release_id=release_id,boundary_release_id=release_id,coverage_release_id=release_id,directory_complete=boolean(),boundary_complete=boolean(),sources={'type':'array','items':ref('PostalSource'),'minItems':3,'maxItems':3}))
# Original office data remains structurally source-labelled; coordinates may be
# omitted/null. Fields are bounded and validated by the explicit P04 adapter.
schemas['PostalOffice']={'type':'object','additionalProperties':False,'required':['source_office_id','postal_code','name','status'],'properties':dict(source_office_id=text(),postal_code=code,name=text(),status=string_enum('active','retired','special','unknown'),coordinates={'anyOf':[{'type':'null'},{'type':'array','items':{'type':'number'},'minItems':2,'maxItems':2}]} )}
schemas['PostalCode']=obj(dict(country_iso={'const':'IN'},postal_code=code,status=string_enum('active','retired','special','unknown'),directory_present=boolean(),geometry_available=boolean(),dataset_complete=boolean(),state=string_enum('AVAILABLE','GEOMETRY_UNAVAILABLE','INCOMPLETE_DATASET'),offices=array(ref('PostalOffice')),release=ref('PostalRelease')))
position={'type':'array','items':{'type':'number'},'minItems':2,'maxItems':2}
ring={'type':'array','items':position,'minItems':4};polygon={'type':'array','items':ring,'minItems':1}
schemas['PostalGeometry']=obj(dict(type={'const':'Feature'},id=text(),geometry=obj(dict(type={'const':'MultiPolygon'},coordinates={'type':'array','items':polygon,'minItems':1})),properties=obj(dict(country_iso={'const':'IN'},postal_code=code,source_feature_ids={'type':'array','items':text(),'minItems':1},dataset_complete=boolean(),boundary_release_id=release_id)),release=ref('PostalRelease')))
schemas['PostalNeighbors']=obj(dict(target=ref('PostalCode'),state=string_enum('COMPLETE','COMPLETE_EMPTY'),complete={'const':True},adjacency_release_id=release_id,algorithm_version=text(),neighbors=array(obj(dict(postal_code=code,relation=string_enum('EDGE_NEIGHBOUR','POINT_CONTACT'),shared_border_m={'type':'number','minimum':0})))))
schemas['PostalPoint']=obj(dict(state=string_enum('MATCH','AMBIGUOUS_MATCH','COMPLETE_EMPTY','INCOMPLETE_DATASET','OUT_OF_COVERAGE'),supported_coverage=boolean(),dataset_complete=boolean(),ambiguous=boolean(),matches=array(obj(dict(country_iso={'const':'IN'},postal_code=code,on_boundary=boolean()))),release=ref('PostalRelease')))
errors=schemas['APIError']['properties']['error']['properties']['code']['enum']
for s in ['UNSUPPORTED_COUNTRY','UNKNOWN_POSTAL_CODE','GEOMETRY_UNAVAILABLE','INCOMPLETE_DATASET','RELEASE_MISMATCH','POSTAL_UNAVAILABLE','COVERAGE_UNAVAILABLE','ADJACENCY_UNAVAILABLE','TOO_COMPLEX']:
 if s not in errors:errors.append(s)
base=d['paths']['/api/v1/postal-codes/at-point']['get']
responses=copy.deepcopy(base['responses'])
for status in ['409','422']:
 responses[status]=copy.deepcopy(responses['400']);responses[status]['description']='Postal state conflict' if status=='409' else 'Response or candidate complexity limit exceeded'
def operation(id,summary,schema,params,geo=False):
 r=copy.deepcopy(responses);r['200']=dict(description='Release-pinned public postal data',content={('application/geo+json' if geo else 'application/json'):{'schema':ref(schema)}})
 return dict(get=dict(operationId=id,summary=summary,parameters=params,responses=r,**{'x-reject-unknown-query-parameters':True}))
pin=dict(name='release_id',**{'in':'query'},required=False,schema=release_id)
country=dict(name='country',**{'in':'path'},required=True,schema={'type':'string','enum':['IN']})
code_param=dict(name='code',**{'in':'path'},required=True,schema=code)
path='/api/v1/countries/{country}/postal-codes/'
for suffix,id,summary,schema in [('{code}','postalCode','Postal identity, offices, provenance and availability','PostalCode'),('{code}/geometry','postalGeometry','Canonical full-precision geometry with source feature identities','PostalGeometry'),('{code}/neighbors','postalNeighbors','Complete compatible graph summaries or explicit missing state','PostalNeighbors')]:
 d['paths'][path+suffix]=operation(id,summary,schema,[country,code_param,pin],schema=='PostalGeometry')
params=copy.deepcopy(base['parameters'])+[pin]
d['paths']['/api/v1/postal-codes/at-point']=operation('postalAtPoint','IN compatibility alias for release-pinned postal point lookup','PostalPoint',params)
d['paths'][path+'at-point']=operation('countryPostalAtPoint','Coverage and all canonical boundary matches with explicit ambiguity','PostalPoint',[country]+params)
p.write_text(json.dumps(d,indent=2)+'\n')
