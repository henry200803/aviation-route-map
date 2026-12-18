precision highp float;
uniform vec2 u_center;
uniform vec2 u_camera;
uniform float u_radius;
uniform float u_flat;
uniform float u_sat;
uniform float u_timeOfLoad;
uniform sampler2D u_mask;
uniform sampler2D u_relief;
uniform sampler2D u_lights;
uniform sampler2D u_earth;

const float PI=3.14159265359;
const float TAU=6.28318530718;
const vec3 air=vec3(0.118,0.58,1.0);

void main(){
  vec2 p=(gl_FragCoord.xy-u_center)/u_radius;
  float r2=dot(p,p);
  float r=sqrt(r2);
  float sun=clamp(.57-p.x*.28+p.y*.42,.05,1.);
  if(u_flat<.5 && r2>=1.0) {
    float d=r-1.0;
    float halo=.50*exp(-d*116.)+.24*exp(-d*26.)+.12*exp(-d*9.);
    vec3 tint=mix(vec3(.075,.26,.64),vec3(.19,.63,1.),sun);
    gl_FragColor=vec4(tint,clamp(halo*(.54+.78*sun),0.,1.)*u_timeOfLoad);
    return;
  }
  float z=sqrt(max(0.,1.0-r2));
  float lat;
  float lon;
  if(u_flat>.5) {
    lon=p.x+u_camera.x;
    lat=2.0*atan(exp(clamp(u_camera.y+p.y,-PI,PI)))-PI*.5;
    if(abs(u_camera.y+p.y)>PI) {gl_FragColor=vec4(.027,.069,.1,1.);return;}
    sun=.64;
    z=1.;
  } else {
    float sl=sin(u_camera.y),cl=cos(u_camera.y);
    lon=atan(p.x,z*cl-p.y*sl)+u_camera.x;
    lat=asin(clamp(p.y*cl+z*sl,-1.,1.));
  }
  vec2 uv=vec2(lon/TAU+.5,.5-lat/PI);
  vec3 geo=texture2D(u_mask,uv).rgb;
  float height=texture2D(u_relief,uv).r-.502;
  float light=texture2D(u_lights,uv).r;
  vec3 ocean=mix(vec3(.022,.071,.129),vec3(.039,.139,.223),.2+.8*sun);
  vec3 land=mix(vec3(.068,.154,.217),vec3(.155,.286,.380),.22+.74*sun);
  land+=height*vec3(.18,.28,.34);
  float outline=(geo.g*.19+geo.b*.32)*(1.0-.8*smoothstep(1800.,4200.,u_radius));
  vec3 surface=mix(ocean,land,geo.r);
  surface=mix(surface,vec3(.41,.64,.74),outline);
  // A quiet geographic graticule. Angular intervals stay constant on zoom.
  float frequency=u_radius<1800.?12.:36.;
  vec2 grid=abs(fract(vec2(lon,lat)*frequency/TAU+.5)-.5)*TAU/frequency;
  float l=1.-smoothstep(0.,1.25,min(grid.x*cos(lat),grid.y)*u_radius);
  surface+=l*vec3(.012,.025,.031);
  surface+=vec3(.48,.39,.25)*pow(max(light-.025,0.),1.28)*.92;
  if(u_sat>.0){
    vec3 earth=texture2D(u_earth,uv).rgb;
    earth=pow(earth,vec3(1.1))*vec3(.86,.89,.93)+vec3(.015,.035,.071);
    surface=mix(surface,mix(earth,vec3(.62,.76,.87),geo.g*.16),u_sat);
  }
  if(u_flat<.5){
    float rim=pow(1.-z,2.9);
    float shadow=clamp(.68+.32*sun+.11*z,0.,1.);
    surface*=shadow;
    surface+=air*(rim*.53+pow(1.-z,12.)*.24)*(.43+.70*sun);
    surface+=vec3(.48,.71,1.)*pow(1.-z,23.)*sun;
    surface+=vec3(.035,.107,.173)*sun*(1.-z);
  }
  gl_FragColor=vec4(surface,u_timeOfLoad);
}
