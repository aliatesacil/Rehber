package org.rehber.bileklik;
import static org.junit.Assert.*;
import java.io.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import java.util.zip.CRC32;
import org.junit.Test;

public class UsbRouteTest {
  static byte[] route() { return RouteBinary.encode(Arrays.asList(new Navigation.Point(41,29,"Başla",3),new Navigation.Point(41.0005,29,"Varış",4))); }
  static class Channel implements UsbRouteTransfer.Channel {
    long now; boolean cancel,wrongIdentity,wrongCrc,denied,silent,failWrite,overflow; int fragment=128,partial=64,stage;
    final ArrayDeque<Byte> replies=new ArrayDeque<>(); final ByteArrayOutputStream writes=new ByteArrayOutputStream(),frame=new ByteArrayOutputStream();
    void reply(String s){for(byte b:s.getBytes(StandardCharsets.US_ASCII))replies.add(b);}
    public long nowMs(){return now;}
    public boolean cancelled(){return cancel;}
    public int read(byte[] data,int timeout){now+=timeout;if(overflow){Arrays.fill(data,(byte)'x');return data.length;}int n=0;while(!replies.isEmpty()&&n<Math.min(fragment,data.length))data[n++]=replies.remove();return n;}
    public int write(byte[] data,int offset,int length,int timeout){now++;if(failWrite)return -1;int n=Math.min(partial,length);writes.write(data,offset,n);
      if(stage==0){assertEquals('H',data[offset]);stage=1;reply(wrongIdentity?"OLD-DEVICE\n":"REHBER-V10-ROUTE/1 MAX=912\n");}
      else if(stage==1){assertEquals('F',data[offset]);stage=2;reply(denied?"ERR hold READ\n":"READY-V10-FLASH1\n");}
      else {frame.write(data,offset,n);byte[] f=frame.toByteArray();if(f.length>=2&&f.length==2+(f[0]&255)+((f[1]&255)<<8)&&!silent){long crc=RouteBinary.checksum(Arrays.copyOfRange(f,2,f.length));reply(String.format(Locale.ROOT,"OK-V10-FLASH1 %08X\n",wrongCrc?crc^1:crc));}}
      return n;
    }
  }
  @Test public void binaryLayoutAndCrc(){byte[] b=route();assertEquals(30,b.length);assertEquals("RBR2",new String(b,0,4,StandardCharsets.US_ASCII));CRC32 crc=new CRC32();crc.update(b,0,b.length-4);assertEquals(crc.getValue(),RouteBinary.checksum(b));assertEquals(3,b[16]);assertEquals(4,b[25]);}
  @Test public void fragmentedRepliesAndPartialWrites()throws Exception{for(int fragment:new int[]{1,2,7,128})for(int partial:new int[]{1,5,64}){Channel c=new Channel();c.fragment=fragment;c.partial=partial;UsbRouteTransfer.send(c,route());assertArrayEquals(route(),Arrays.copyOfRange(c.frame.toByteArray(),2,c.frame.size()));}}
  @Test public void wrongIdentityNeverWritesRoute()throws Exception{Channel c=new Channel();c.wrongIdentity=true;try{UsbRouteTransfer.send(c,route());fail();}catch(IOException expected){}assertEquals("H",c.writes.toString("US-ASCII"));}
  @Test public void rejectionNeverWritesPayload()throws Exception{Channel c=new Channel();c.denied=true;try{UsbRouteTransfer.send(c,route());fail();}catch(IOException expected){}assertEquals(0,c.frame.size());}
  @Test public void noFalseSuccess()throws Exception{for(int fault=0;fault<5;fault++){Channel c=new Channel();c.wrongCrc=fault==0;c.silent=fault==1;c.cancel=fault==2;c.failWrite=fault==3;c.overflow=fault==4;try{UsbRouteTransfer.send(c,route());fail("fault "+fault);}catch(IOException expected){}}}
  @Test public void geometricTurnValidation(){List<Navigation.Point> p=Arrays.asList(new Navigation.Point(41,29,"Başla",3),new Navigation.Point(41.0005,29,"Sağ",2),new Navigation.Point(41.0005,29.0007,"Varış",4));assertEquals(39,RouteBinary.encode(p).length);p=new ArrayList<>(p);p.set(1,new Navigation.Point(41.0005,29,"Yanlış",1));try{RouteBinary.encode(p);fail();}catch(IllegalArgumentException expected){}}
  @Test public void limitsAndNoEarlyArrival(){for(List<Navigation.Point> p:Arrays.asList(Collections.<Navigation.Point>emptyList(),Arrays.asList(new Navigation.Point(41,29,"Başla",1),new Navigation.Point(41.0005,29,"Varış",4)),Arrays.asList(new Navigation.Point(41,29,"Başla",3),new Navigation.Point(41.00001,29,"Varış",4)))){try{RouteBinary.encode(p);fail();}catch(IllegalArgumentException expected){}}}
}
