package org.rehber.bileklik;
import static org.junit.Assert.*;
import org.junit.Test;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

public class CellularSettingsTest {
  static final String PEM="-----BEGIN CERTIFICATE-----\n"+"A".repeat(64)+"\n"+"A".repeat(64)+"\n-----END CERTIFICATE-----\n";
  static byte[] record(){return CellularSettingsBinary.encode("internet","read.example","a".repeat(64),PEM);}
  static class Channel implements UsbRouteTransfer.Channel {
    long now;int stage,partial=64,fragment=128;boolean deny,wrong,silent,cancel,badIdentity,overflow;
    final ArrayDeque<Byte> replies=new ArrayDeque<>();final ByteArrayOutputStream frame=new ByteArrayOutputStream(),commands=new ByteArrayOutputStream();byte[] borrowed;
    void reply(String s){for(byte b:s.getBytes(StandardCharsets.US_ASCII))replies.add(b);}
    public long nowMs(){return now;}public boolean cancelled(){return cancel;}
    public int read(byte[] b,int timeout){now+=timeout;if(overflow){Arrays.fill(b,(byte)'x');return b.length;}int n=0;while(!replies.isEmpty()&&n<Math.min(fragment,b.length))b[n++]=replies.remove();return n;}
    public int write(byte[] b,int offset,int length,int timeout){now++;int n=Math.min(partial,length);
      if(stage==0){assertEquals('K',b[offset]);commands.write(b[offset]);stage=1;reply(badIdentity?"REHBER-V10-ROUTE/1 MAX=912\n":"REHBER-V10-CONFIG/1 MAX=4366\n");}
      else if(stage==1){assertEquals('P',b[offset]);commands.write(b[offset]);stage=2;reply(deny?"ERR hold READ\n":"READY-V10-CONFIG1\n");}
      else{borrowed=b;frame.write(b,offset,n);byte[] f=frame.toByteArray();if(f.length>=2&&f.length==2+(f[0]&255)+((f[1]&255)<<8)&&!silent){long crc=CellularSettingsBinary.checksum(Arrays.copyOfRange(f,2,f.length));reply(String.format(Locale.ROOT,"OK-V10-CONFIG1 %08X\n",wrong?crc^1:crc));}}
      return n;
    }
  }
  @Test public void clearRecordAndChecksum(){byte[] b=CellularSettingsBinary.clear();assertEquals(16,b.length);assertEquals(1,b[10]);CellularSettingsBinary.checksum(b);b[6]=1;try{CellularSettingsBinary.checksum(b);fail();}catch(IllegalArgumentException expected){}}
  @Test public void fragmentedPartialAndClearedTransferBuffer()throws Exception{for(int part:new int[]{1,7,64})for(int fragment:new int[]{1,3,128}){Channel c=new Channel();c.partial=part;c.fragment=fragment;byte[] b=record();UsbRouteTransfer.sendSettings(c,b);assertArrayEquals(b,Arrays.copyOfRange(c.frame.toByteArray(),2,c.frame.size()));for(byte v:c.borrowed)assertEquals(0,v);}}
  @Test public void failuresNeverBecomeSuccess()throws Exception{for(int f=0;f<6;++f){Channel c=new Channel();c.deny=f==0;c.wrong=f==1;c.silent=f==2;c.cancel=f==3;c.badIdentity=f==4;c.overflow=f==5;
    try{UsbRouteTransfer.sendSettings(c,record());fail("fault "+f);}catch(IOException expected){}
    if(c.deny||c.badIdentity)assertEquals(0,c.frame.size());if(c.badIdentity)assertEquals("K",c.commands.toString("US-ASCII"));
    if(c.borrowed!=null)for(byte v:c.borrowed)assertEquals(0,v);
  }}
  @Test public void clearUsesSameVerifiedProtocol()throws Exception{Channel c=new Channel();UsbRouteTransfer.sendSettings(c,CellularSettingsBinary.clear());assertEquals(18,c.frame.size());}
  @Test public void rejectsCommandsAndUnicode(){for(String value:new String[]{"",".internet","bad\"AT","internet\r","Türkçe","a".repeat(64)}){
    try{CellularSettingsBinary.encode(value,"read.example","a".repeat(64),PEM);fail(value);}catch(IllegalArgumentException expected){}
  }for(String value:new String[]{"https://read.example","read.example/path","read.example:443","127.0.0.1","-a.example","a..example"}){
    try{CellularSettingsBinary.encode("internet",value,"a".repeat(64),PEM);fail(value);}catch(IllegalArgumentException expected){}
  }}
  static String pemOfLength(int n){String head="-----BEGIN CERTIFICATE-----\n",tail="-----END CERTIFICATE-----\n";int body=n-head.length()-tail.length();StringBuilder b=new StringBuilder(head);while(body>0){int line=Math.min(64,body-1);b.append("A".repeat(line)).append('\n');body-=line+1;}return b.append(tail).toString();}
  /** V11 bracelets reject PEM above 3584 bytes, so the app must not accept a longer one. */
  @Test public void pemLimitMatchesV11(){String ok=pemOfLength(CellularSettingsBinary.MAX_PEM),big=pemOfLength(CellularSettingsBinary.MAX_PEM+1);assertEquals(3584,ok.length());assertEquals(3585,big.length());
    assertTrue(CellularSettingsBinary.encode("internet","read.example","a".repeat(64),ok).length<=CellularSettingsBinary.MAX_BYTES);
    try{CellularSettingsBinary.encode("internet","read.example","a".repeat(64),big);fail();}catch(IllegalArgumentException expected){}}
  @Test public void tokenBounds(){for(String token:new String[]{"a".repeat(31),"a".repeat(129),"a".repeat(32)+"\r\n"}){try{CellularSettingsBinary.encode("internet","a.example",token,PEM);fail();}catch(IllegalArgumentException expected){}}}
  @Test public void syntheticEnvelopeIsNotAcceptedAsCertificate(){try{CellularSettingsBinary.certificate(PEM.getBytes(StandardCharsets.US_ASCII));fail();}catch(IllegalArgumentException expected){}}
  @Test public void realCaImport()throws Exception{try(InputStream in=getClass().getResourceAsStream("/settings-test-ca.pem")){assertNotNull(in);String pem=CellularSettingsBinary.certificate(in.readAllBytes());assertTrue(pem.startsWith("-----BEGIN CERTIFICATE-----\n"));assertTrue(CellularSettingsBinary.encode("internet","read.example","a".repeat(64),pem).length<=CellularSettingsBinary.MAX_BYTES);}}
}
