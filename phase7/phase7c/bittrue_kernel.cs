// Integer reference kernel for ASYM_F99. Constants are supplied as quantized ROM words.
using System;
using System.IO;
using System.Numerics;

class Audit
{
    public readonly string Name;
    public readonly int Low, Middle, Full;
    public long N, OverLow, OverMiddle, OverFull;
    public int PeakBits;
    public Audit(string name, int low, int middle, int full) { Name=name; Low=low; Middle=middle; Full=full; }
    public void Bits(int bits) {
        N++; if(bits>PeakBits) PeakBits=bits;
        if(bits>Low) OverLow++; if(bits>Middle) OverMiddle++; if(bits>Full) OverFull++;
    }
    public void Peak(ulong magnitude, bool signed) { Bits(Kernel.BitLength(magnitude)+(signed?1:0)); }
}

struct Wide : IComparable<Wide>
{
    public ulong Lo, Mid, Hi;
    public int CompareTo(Wide b) {
        if(Hi!=b.Hi) return Hi>b.Hi?1:-1;
        if(Mid!=b.Mid) return Mid>b.Mid?1:-1;
        return Lo==b.Lo?0:(Lo>b.Lo?1:-1);
    }
    public int Bits() { return Hi!=0?128+Kernel.BitLength(Hi):(Mid!=0?64+Kernel.BitLength(Mid):Kernel.BitLength(Lo)); }
}

class Kernel
{
    const int Frames=120, Rows=12, Cells=24, Grid=81, History=48, MinHistory=16;
    const int TwiddleF=26, HistF=24, RankF=21, RdF=19;
    const int RefF=11, ResidF=10, EmaF=12, GateF=13, CohF=20;
    // The declared accumulator widths, with two smaller comparison budgets.
    // A signed magnitude audit includes a sign bit, so exactly -2^(B-1) is conservative.
    readonly Audit[] audit = {
        new Audit("history_fft_butterfly",32,34,36), new Audit("history_fft_twiddle",56,60,63),
        new Audit("history_fft_rank",48,56,63), new Audit("fft_amplitude",14,15,16),
        new Audit("history_power_sum",32,36,38), new Audit("coherence_cross",52,56,63),
        new Audit("prediction_product",36,40,44), new Audit("prediction_store",14,15,16),
        new Audit("residual_store",14,15,16), new Audit("total_ema_acc",32,34,36),
        new Audit("profile_ema_acc",32,34,36), new Audit("ema_state",18,19,20),
        new Audit("f99_cross",28,30,34), new Audit("fit_dot",38,42,46),
        new Audit("fit_norm_squared",38,42,48), new Audit("fit_cross",96,112,144),
        new Audit("rd_fft_butterfly",30,34,36), new Audit("rd_fft_twiddle",52,58,63),
        new Audit("rd_output",16,17,18)
    };
    readonly long[] wr=new long[512], wi=new long[512];
    readonly long[] coh=new long[History+1];
    readonly int[] tauAlt=new int[4]; // fractions 9, 11, 15, 17
    readonly int[] altFrac={9,11,15,17};
    readonly int[] cohAltFrac={12,16,18};
    readonly long[,] cohAlt=new long[3,History+1];
    readonly long[,] gateChanges=new long[4,2]; // symmetry, effective
    readonly long[] cohChanges=new long[3];
    long gateTrials, cohTrials, storeSaturations;
    int tau;
    readonly long[,,] template=new long[3,Grid,Rows];
    readonly long[,] templateNorm=new long[3,Grid];
    readonly long[,] c01=new long[Grid,Grid], c02=new long[Grid,Grid], c12=new long[Grid,Grid];
    readonly long[] total0=new long[Cells], profile0=new long[Cells];
    readonly int[] rev256=Reversal(256), rev512=Reversal(512);

    public static int BitLength(ulong v) {
        int n=0; if(v>=1UL<<32){v>>=32;n+=32;} if(v>=1UL<<16){v>>=16;n+=16;}
        if(v>=1UL<<8){v>>=8;n+=8;} if(v>=1UL<<4){v>>=4;n+=4;}
        if(v>=1UL<<2){v>>=2;n+=2;} if(v>=1UL<<1){v>>=1;n+=1;} return n+(v!=0?1:0);
    }
    static ulong Mag(long v) { return (ulong)(v<0?-v:v); }
    static ulong Max(ulong a, long b) { ulong x=Mag(b); return x>a?x:a; }
    static long RoundShift(long v, int shift) {
        if(shift==0) return v;
        long q=v>>shift, rem=v-(q<<shift), half=1L<<(shift-1);
        return q+((rem>half || (rem==half && (q&1)!=0))?1:0);
    }
    static long RoundDiv(long v,long d) {
        long a=v<0?-v:v, q=a/d, r=a%d;
        if(r>d-r || (r==d-r && (q&1)!=0)) q++;
        return v<0?-q:q;
    }
    long Store(long v,int bits,int stage) {
        audit[stage].Bits(BitLength((ulong)(v<0?-v-1:v))+1);
        long hi=(1L<<(bits-1))-1,lo=-(1L<<(bits-1));
        if(v>hi){storeSaturations++;return hi;} if(v<lo){storeSaturations++;return lo;} return v;
    }
    static int[] Reversal(int n) {
        int[] rev=new int[n];
        for(int k=1;k<n;k++) rev[k]=(rev[k>>1]>>1)|((k&1)*(n>>1));
        return rev;
    }
    // Exact unsigned 64-by-64 multiplication in two 64-bit limbs.
    static void Mul64(ulong a,ulong b,out ulong hi,out ulong lo) {
        ulong a0=(uint)a,a1=a>>32,b0=(uint)b,b1=b>>32;
        ulong p00=a0*b0,p01=a0*b1,p10=a1*b0,p11=a1*b1;
        ulong middle=(p00>>32)+(uint)p01+(uint)p10;
        lo=(middle<<32)|(uint)p00;
        hi=p11+(p01>>32)+(p10>>32)+(middle>>32);
    }
    static Wide Mul3(ulong a,ulong b,ulong c) {
        ulong h,l,h0,l0,h1,l1; Mul64(a,b,out h,out l);
        Mul64(l,c,out h0,out l0); Mul64(h,c,out h1,out l1);
        ulong mid=unchecked(h0+l1);
        return new Wide{Lo=l0,Mid=mid,Hi=h1+(mid<h0?1UL:0UL)};
    }
    static void MaxWide(ref Wide max,Wide v) { if(v.CompareTo(max)>0) max=v; }

    void ReadRom(BinaryReader r) {
        for(int k=0;k<512;k++){wr[k]=r.ReadInt32();wi[k]=r.ReadInt32();}
        for(int k=0;k<=History;k++) coh[k]=r.ReadInt32();
        tau=r.ReadInt32(); for(int k=0;k<4;k++) tauAlt[k]=r.ReadInt32();
        for(int f=0;f<3;f++) for(int k=0;k<=History;k++) cohAlt[f,k]=r.ReadInt32();
        for(int p=0;p<3;p++)for(int k=0;k<Grid;k++)for(int x=0;x<Rows;x++) template[p,k,x]=r.ReadInt32();
        for(int i=0;i<Cells;i++)total0[i]=r.ReadInt32();
        for(int i=0;i<Cells;i++)profile0[i]=r.ReadInt32();
        for(int p=0;p<3;p++)for(int k=0;k<Grid;k++)for(int x=0;x<Rows;x++)templateNorm[p,k]+=template[p,k,x]*template[p,k,x];
        for(int i=0;i<Grid;i++)for(int j=0;j<Grid;j++)for(int x=0;x<Rows;x++){
            c01[i,j]+=template[0,i,x]*template[1,j,x]; c02[i,j]+=template[0,i,x]*template[2,j,x]; c12[i,j]+=template[1,i,x]*template[2,j,x];
        }
    }

    // Inputs are already in bit-reversed order. History FFT is unscaled. RD FFT uses
    // /2 on each even stage, plus a final 1/sqrt(2) for 512 points (unitary scaling).
    void Fft(long[] re,long[] im,int n,bool inverse,bool rd) {
        int stage=0;
        for(int len=2;len<=n;len<<=1){
            stage++; int half=len>>1, stride=512/len; bool scale=rd && (stage%2==0);
            ulong peak=0,prod=0;
            for(int b=0;b<n;b+=len)for(int j=0;j<half;j++){
                int u=b+j,v=u+half; long xr=re[v],xi=im[v],tr,ti;
                if(j==0 || (xr==0 && xi==0)){tr=xr;ti=xi;}
                else {
                    int k=j*stride; long wre=wr[k],wim=inverse?-wi[k]:wi[k];
                    long m0=xr*wre,m1=xi*wim,m2=xr*wim,m3=xi*wre;
                    long pr=m0-m1,pi=m2+m3;
                    prod=Max(Max(Max(Max(Max(Max(prod,m0),m1),m2),m3),pr),pi);
                    tr=RoundShift(pr,TwiddleF);ti=RoundShift(pi,TwiddleF);
                }
                long ar=re[u],ai=im[u],a=ar+tr,bv=ai+ti,c=ar-tr,d=ai-ti;
                peak=Max(Max(Max(Max(peak,a),bv),c),d);
                if(scale){a=RoundShift(a,1);bv=RoundShift(bv,1);c=RoundShift(c,1);d=RoundShift(d,1);}
                re[u]=a;im[u]=bv;re[v]=c;im[v]=d;
            }
            audit[rd?16:0].Peak(peak,true);audit[rd?17:1].Peak(prod,true);
        }
        if(rd && n==512){
            // cos(pi/4), provided by the same integer twiddle ROM.
            long factor=wr[64]; ulong peak=0,prod=0;
            for(int k=0;k<n;k++){
                long pr=re[k]*factor,pi=im[k]*factor; prod=Max(Max(prod,pr),pi);
                re[k]=RoundShift(pr,TwiddleF);im[k]=RoundShift(pi,TwiddleF);peak=Max(Max(peak,re[k]),im[k]);
            }
            audit[16].Peak(peak,true);audit[17].Peak(prod,true);
        }
    }

    // Integer coordinate-search comparison. Squaring is used only after comparing sign.
    void Fit(long[] profile,int[] previous,long[,] dots) {
        ulong maxDot=0,maxNorm=0; Wide maxCross=new Wide();
        for(int p=0;p<3;p++) for(int k=0;k<Grid;k++){
            long d=0;for(int x=0;x<Rows;x++){d+=template[p,k,x]*Math.Min(profile[2*x],profile[2*x+1]);maxDot=Max(maxDot,d);}dots[p,k]=d;
        }
        for(int pass=0;pass<2;pass++)for(int p=0;p<3;p++){
            int best=0; long bd=0,bn=1;
            for(int k=0;k<Grid;k++){
                int i=p==0?k:previous[0],j=p==1?k:previous[1],l=p==2?k:previous[2];
                long pairDot=dots[0,i]+dots[1,j],d=pairDot+dots[2,l];maxDot=Max(maxDot,pairDot);
                long norm=templateNorm[0,i]+templateNorm[1,j]+templateNorm[2,l]+2*(c01[i,j]+c02[i,l]+c12[j,l]);
                maxDot=Max(maxDot,d);maxNorm=Max(maxNorm,norm);
                if(norm<=0)throw new Exception("Non-positive template norm");
                bool take=k==0;
                if(k!=0){
                    if(d>=0 && bd<0)take=true;
                    else if(d<0 && bd>=0)take=false;
                    else {
                        Wide a=Mul3(Mag(d),Mag(d),(ulong)bn),b=Mul3(Mag(bd),Mag(bd),(ulong)norm);
                        MaxWide(ref maxCross,a);MaxWide(ref maxCross,b);
                        int diff=a.CompareTo(b);take=d>=0?diff>0:diff<0;
                    }
                }
                if(take){best=k;bd=d;bn=norm;}
            }
            previous[p]=best;
        }
        audit[13].Peak(maxDot,true);audit[14].Peak(maxNorm,false);audit[15].Bits(maxCross.Bits());
    }

    void ExecuteHistory(BinaryReader r,BinaryWriter w) {
        bool trace=r.ReadByte()!=0;
        int[] inputR=new int[Frames*Cells],inputI=new int[Frames*Cells];
        for(int k=0;k<inputR.Length;k++){inputR[k]=r.ReadInt32();inputI[k]=r.ReadInt32();}
        long[] total=(long[])total0.Clone(),profile=(long[])profile0.Clone();
        long[] fr=new long[256],fi=new long[256],roll=new long[Cells];
        long[,] dots=new long[3,Grid];int[] previous={Grid/2,Grid/2,Grid/2};
        short[] hist=new short[Frames*3];byte[] applied=new byte[Frames*Cells];
        int[] totalTrace=trace?new int[Frames*Cells]:null,profileTrace=trace?new int[Frames*Cells]:null;
        short[] binTrace=trace?new short[Frames*Cells]:null; byte[] cohTrace=trace?new byte[Frames*Cells]:null,openTrace=trace?new byte[Frames*Cells]:null;
        bool[] open=new bool[Cells];bool[,] openAlt=new bool[4,Cells];
        for(int t=0;t<Frames;t++){
            int count=Math.Min(t,History);
            if(t>0)Fit(profile,previous,dots);
            for(int p=0;p<3;p++)hist[3*t+p]=(short)previous[p];
            // All gate comparisons precede the EMA updates, including the other Doppler column.
            if(t>0)for(int c=0;c<Cells;c++){
                long a=Math.Max(total[c],0),b=Math.Max(total[c^1],0);
                long left=a<<GateF,right=b*tau; audit[12].Peak(Max(Mag(left),right),false);open[c]=left>right;
                gateTrials++;
                for(int f=0;f<4;f++){
                    openAlt[f,c]=(a<<altFrac[f])>b*tauAlt[f];
                    if(openAlt[f,c]!=open[c])gateChanges[f,0]++;
                }
            }
            for(int c=0;c<Cells;c++){
                int ix=t*Cells+c;long nr=inputR[ix],ni=inputI[ix],power=nr*nr+ni*ni;
                long sr=nr,si=ni; bool coherent=false;int bin=0;
                long predR=0,predI=0;
                if(t>=MinHistory){
                    Array.Clear(fr,0,256);Array.Clear(fi,0,256);
                    for(int k=0;k<count;k++){
                        int at=(t-count+k)*Cells+c;fr[rev256[k]]=((long)inputR[at])<<(HistF-RefF);fi[rev256[k]]=((long)inputI[at])<<(HistF-RefF);
                    }
                    Fft(fr,fi,256,false,false);
                    long best=-1;
                    for(int k=0;k<256;k++){
                        long x=RoundShift(fr[k],HistF-RankF),y=RoundShift(fi[k],HistF-RankF),p=x*x+y*y;
                        if(p>best){best=p;bin=k;}
                    }
                    audit[2].Peak((ulong)best,false);
                    long ar=Store(RoundDiv(fr[bin],((long)count)<<(HistF-RefF)),16,3);
                    long ai=Store(RoundDiv(fi[bin],((long)count)<<(HistF-RefF)),16,3);
                    long cp=ar*ar+ai*ai; long diff=Math.Max(roll[c]-count*cp,0);
                    long lhs=(long)count*(count-1)*cp;long left=lhs<<CohF,right=diff*coh[count];
                    audit[4].Peak((ulong)roll[c],false);audit[5].Peak(Max(Mag(left),right),false);
                    coherent=left>right;cohTrials++;
                    for(int f=0;f<3;f++)if(((lhs<<cohAltFrac[f])>diff*cohAlt[f,count])!=coherent)cohChanges[f]++;
                    int phase=(2*bin*count)&511;
                    long p0=ar*wr[phase],p1=ai*wi[phase],p2=-ar*wi[phase],p3=ai*wr[phase];
                    long pr=p0+p1,pi=p2+p3;
                    audit[6].Peak(Max(Max(Max(Max(Max(Mag(p0),p1),p2),p3),pr),pi),true);
                    predR=Store(RoundShift(pr,RefF+TwiddleF-ResidF),16,7);
                    predI=Store(RoundShift(pi,RefF+TwiddleF-ResidF),16,7);
                }
                // Phase 7B rounds the residual even if coherent is false; the symmetry
                // decision still selects that rounded residual when open.
                long rr=Store(RoundShift(nr-(coherent?(predR<<(RefF-ResidF)):0),RefF-ResidF),16,8);
                long ri=Store(RoundShift(ni-(coherent?(predI<<(RefF-ResidF)):0),RefF-ResidF),16,8);
                if(open[c]){sr=rr;si=ri;}
                if(coherent && open[c])applied[ix]=1;
                if(t>0 && coherent)for(int f=0;f<4;f++)if(openAlt[f,c]!=open[c])gateChanges[f,1]++;
                long selectedPower=open[c]?((sr*sr+si*si)<<(2*(RefF-ResidF))):power;
                long totalTerm=7*total[c]<<(2*RefF-EmaF),profileTerm=7*profile[c]<<(2*RefF-EmaF);
                long newTotal=totalTerm+power;
                long partialProfile=profileTerm+selectedPower,newProfile=partialProfile-(1L<<(2*RefF));
                audit[9].Peak(Max(Max(Mag(totalTerm),power),newTotal),true);
                audit[10].Peak(Max(Max(Max(Mag(profileTerm),selectedPower),partialProfile),newProfile),true);
                total[c]=Store(RoundShift(newTotal,3+2*RefF-EmaF),20,11);
                profile[c]=Store(RoundShift(newProfile,3+2*RefF-EmaF),20,11);
                if(trace){totalTrace[ix]=(int)total[c];profileTrace[ix]=(int)profile[c];binTrace[ix]=(short)bin;cohTrace[ix]=coherent?(byte)1:(byte)0;openTrace[ix]=open[c]?(byte)1:(byte)0;}
                roll[c]+=power;
                if(t>=History){int old=(t-History)*Cells+c;long x=inputR[old],y=inputI[old];roll[c]-=x*x+y*y;}
            }
        }
        foreach(short x in hist)w.Write(x);w.Write(applied);
        if(trace){foreach(int x in totalTrace)w.Write(x);foreach(int x in profileTrace)w.Write(x);foreach(short x in binTrace)w.Write(x);w.Write(cohTrace);w.Write(openTrace);}
    }

    void ExecuteRd(BinaryReader r,BinaryWriter w) {
        const int n=512,m=256;long[] re=new long[n*m],im=new long[n*m];
        for(int k=0;k<re.Length;k++){re[k]=((long)r.ReadInt32())<<(RdF-16);im[k]=((long)r.ReadInt32())<<(RdF-16);}
        long[] fr=new long[n],fi=new long[n];
        for(int b=0;b<m;b++){
            for(int k=0;k<n;k++){fr[rev512[k]]=re[k*m+b];fi[rev512[k]]=im[k*m+b];}
            Fft(fr,fi,n,true,true);
            for(int k=0;k<n;k++){re[k*m+b]=fr[k];im[k*m+b]=fi[k];}
        }
        fr=new long[m];fi=new long[m];
        for(int a=0;a<n;a++){
            for(int b=0;b<m;b++){fr[rev256[b]]=re[a*m+b];fi[rev256[b]]=im[a*m+b];}
            Fft(fr,fi,m,false,true);
            for(int b=0;b<m;b++){int j=(b+m/2)%m;w.Write((int)Store(RoundShift(fr[j],RdF-RefF),18,18));w.Write((int)Store(RoundShift(fi[j],RdF-RefF),18,18));}
        }
    }

    void WriteAudit(BinaryWriter w) {
        w.Write(audit.Length);foreach(Audit a in audit){w.Write(a.Name);w.Write(a.Low);w.Write(a.Middle);w.Write(a.Full);w.Write(a.N);w.Write(a.PeakBits);w.Write(a.OverLow);w.Write(a.OverMiddle);w.Write(a.OverFull);}
        w.Write(storeSaturations);w.Write(gateTrials);w.Write(cohTrials);
        for(int f=0;f<4;f++){w.Write(gateChanges[f,0]);w.Write(gateChanges[f,1]);}
        for(int f=0;f<3;f++)w.Write(cohChanges[f]);
    }
    static void SelfTest() {
        Random random=new Random(20261224);byte[] b=new byte[8];
        for(int i=0;i<2000;i++){
            random.NextBytes(b);ulong x=BitConverter.ToUInt64(b,0);random.NextBytes(b);ulong y=BitConverter.ToUInt64(b,0);random.NextBytes(b);ulong z=BitConverter.ToUInt64(b,0);
            Wide p=Mul3(x,y,z);BigInteger got=((BigInteger)p.Hi<<128)+((BigInteger)p.Mid<<64)+p.Lo;
            if(got!=(BigInteger)x*y*z)throw new Exception("wide multiplication mismatch");
        }
        if(RoundShift(-5,1)!=-2 || RoundShift(-3,1)!=-2 || RoundShift(3,1)!=2 || RoundShift(5,1)!=2 || RoundDiv(-5,2)!=-2)throw new Exception("rounding mismatch");
        Console.WriteLine("integer wide multiplication and rounding self-test passed");
    }
    static void Main(string[] args) {
        if(args.Length>0 && args[0]=="--selftest"){SelfTest();return;}
        Kernel k=new Kernel();using(BinaryReader r=new BinaryReader(Console.OpenStandardInput()))using(BinaryWriter w=new BinaryWriter(Console.OpenStandardOutput())){
            k.ReadRom(r);
            while(true){int op=r.ReadByte();if(op==0)break;if(op==1)k.ExecuteHistory(r,w);else if(op==2)k.ExecuteRd(r,w);else if(op==3)k.WriteAudit(w);else throw new Exception("Unknown operation");w.Flush();}
        }
    }
}
