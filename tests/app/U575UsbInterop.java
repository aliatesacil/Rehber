import org.rehber.bileklik.Navigation;
import org.rehber.bileklik.RouteBinary;
import org.rehber.bileklik.UsbRouteTransfer;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
public final class U575UsbInterop {
 static final class Channel implements UsbRouteTransfer.Channel,AutoCloseable {
  Process peer;BufferedReader responses;PrintWriter commands;ArrayDeque<Byte> rx=new ArrayDeque<>();
  long now;int fragment,partial,fault,stage=0,frames=0,saves=0,points=0;
  Channel(String executable,int f,int p,int failure)throws Exception{
   fragment=f;partial=p;fault=failure;peer=new ProcessBuilder(executable).redirectError(ProcessBuilder.Redirect.INHERIT).start();
   responses=new BufferedReader(new InputStreamReader(peer.getInputStream(),StandardCharsets.US_ASCII));
   commands=new PrintWriter(peer.getOutputStream(),true,StandardCharsets.US_ASCII);
  }
  void step(int delta,String hex)throws IOException{
   now+=delta;commands.println(delta+" "+hex);String answer=responses.readLine();if(answer==null)throw new IOException("peer exited");
   String[] parts=answer.split(" ");saves=Integer.parseInt(parts[1]);points=Integer.parseInt(parts[2]);
   if(!parts[0].equals("-"))for(int i=0;i<parts[0].length();i+=2)rx.add((byte)Integer.parseInt(parts[0].substring(i,i+2),16));
  }
  public long nowMs(){return now;}public boolean cancelled(){return false;}
  public int read(byte[] bytes,int timeout)throws IOException{
   if(rx.isEmpty())step(timeout,"-");else step(1,"-");int n=0;while(!rx.isEmpty()&&n<Math.min(fragment,bytes.length))bytes[n++]=rx.remove();return n;
  }
  public int write(byte[] bytes,int offset,int length,int timeout)throws IOException{
   int n=Math.min(partial,length);
   if(stage==0){if(bytes[offset]!='H')throw new IOException("expected H");stage=1;}
   else if(stage==1){if(bytes[offset]!='F')throw new IOException("expected F");stage=2;}
   else if(frames++==0&&fault!=0)step(0,fault==1?"STOP":fault==2?"RESET":"-");
   StringBuilder hex=new StringBuilder();for(int i=0;i<n;i++){int v=bytes[offset+i]&255;if(stage==2&&frames>0&&fault==3&&offset+i==bytes.length-1)v^=1;hex.append(String.format(Locale.ROOT,"%02X",v));}
   step(1,hex.toString());return n;
  }
  public void close()throws Exception{commands.close();if(peer.waitFor()!=0)throw new IOException("peer failed");}
 }
 static byte[] route(int n){List<Navigation.Point> p=new ArrayList<>();for(int i=0;i<n;i++)p.add(new Navigation.Point(41+i*0.0003,29,"P"+i,i==n-1?4:3));return RouteBinary.encode(p);}
 public static void main(String[] args)throws Exception{
  int cases=0;for(int n:new int[]{2,100})for(int f:new int[]{1,7,128})for(int p:new int[]{1,64}){
   try(Channel c=new Channel(args[0],f,p,0)){UsbRouteTransfer.send(c,route(n));if(c.saves!=1||c.points!=n)throw new AssertionError("no actual commit");}cases++;
  }
  for(int fault=1;fault<=3;fault++)try(Channel c=new Channel(args[0],7,64,fault)){
   boolean rejected=false;try{UsbRouteTransfer.send(c,route(2));}catch(IOException expected){rejected=true;}
   if(!rejected||c.saves!=0)throw new AssertionError("false success "+fault);cases++;
  }
  System.out.println("PASS: "+cases+" actual Java sender -> C++ USB service/journal interactions; fragments/partial writes/2 and100points/STOP/reset/corruption; transport/storage effects mocked.");
 }
}
