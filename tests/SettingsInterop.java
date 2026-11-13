import org.rehber.bileklik.CellularSettingsBinary;
public final class SettingsInterop {
 public static void main(String[] args){
  String pem="-----BEGIN CERTIFICATE-----\n"+"A".repeat(64)+"\n"+"A".repeat(64)+"\n-----END CERTIFICATE-----\n";
  for(String apn:new String[]{"internet","provider.example","a","a".repeat(63)})for(int length:new int[]{32,64,128}){
   byte[] b=CellularSettingsBinary.encode(apn,"read.example","t".repeat(length),pem);
   for(byte v:b)System.out.printf("%02x",v&255);System.out.println();
  }
  for(byte v:CellularSettingsBinary.clear())System.out.printf("%02x",v&255);System.out.println();
 }
}
