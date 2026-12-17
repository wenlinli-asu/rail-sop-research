/* Exhaustive minimum over every joint selection of four trains, B2 rows (regular or other releases), doubles that are exact here.
   stdin: T, 4 x (dir rel), p, then 5*(T+1) prices (AX, XY, YB, X, Y). Cost: sum(c-r-2) + sum_rows min_s [mu r + p r^2], r = n+s-1.
   Prints: minimum over all, minimum over feasible, number feasible, number of all minimisers, number of infeasible minimisers, selections. */
#include <stdio.h>
#include <math.h>
#define R 400
static double f[R][5]; static int L; static int T;
static int claims(int east,int a,int b,int c,int*o){int l=east?a:c,r=east?c:a;o[0]=l;o[1]=l+1;o[2]=b+L;o[3]=b+L+1;o[4]=r+2*L;o[5]=r+2*L+1;o[6]=(east?a:b)+1+3*L;o[7]=(east?b:a)+1+4*L;return 8;}
static int P[4][3000][8], C[4][3000], N[4];
int main(void){int d[4],r[4];double p;if(scanf("%d",&T)!=1)return 1;L=T+1;for(int i=0;i<4;i++)if(scanf("%d %d",d+i,r+i)!=2)return 1;if(scanf("%lf",&p)!=1)return 1;
 double base=0;for(int i=0;i<5*L;i++){double m;if(scanf("%lf",&m)!=1)return 1;for(int n=0;n<5;n++){double b=1e18;for(int s=0;s<4;s++){double q=n+s-1,v=m*q+p*q*q;if(v<b)b=v;}f[i][n]=b;}base+=f[i][0];}
 for(int i=0;i<4;i++)for(int a=r[i];a<T;a++)for(int b=a+1;b<T;b++)for(int c=b+1;c<T;c++){claims(d[i],a,b,c,P[i][N[i]]);C[i][N[i]++]=c-r[i]-2;}
 static int u[R];double best=1e18,fb=1e18;long long nf=0,nm=0,ni=0,all=0;
 #define ADD(i,j,v,o) for(int z_=0;z_<8;z_++){int w=P[i][j][z_];v+=f[w][u[w]+1]-f[w][u[w]];if(u[w])o=1;u[w]++;}
 #define DEL(i,j) for(int z_=0;z_<8;z_++)u[P[i][j][z_]]--;
 for(int i=0;i<N[0];i++){double v0=base+C[0][i];int o0=0;ADD(0,i,v0,o0)
 for(int j=0;j<N[1];j++){double v1=v0+C[1][j];int o1=o0;ADD(1,j,v1,o1)
 for(int k=0;k<N[2];k++){double v2=v1+C[2][k];int o2=o1;ADD(2,k,v2,o2)
 for(int l=0;l<N[3];l++){double v=v2+C[3][l];int o=o2;for(int q=0;q<8;q++){int w=P[3][l][q];v+=f[w][u[w]+1]-f[w][u[w]];if(u[w])o=1;}
  all++;if(!o){nf++;double z=C[0][i]+C[1][j]+C[2][k]+C[3][l];if(z<fb)fb=z;}
  if(v<best-1e-9){best=v;nm=1;ni=o;}else if(v<best+1e-9){nm++;ni+=o;}}
 DEL(2,k)}DEL(1,j)}DEL(0,i)}
 printf("%.10f %.0f %lld %lld %lld %lld\n",best,fb,nf,nm,ni,all);return 0;}
