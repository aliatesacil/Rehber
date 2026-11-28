import java.util.*;
import org.rehber.bileklik.*;
public final class RouteInterop {
 public static void main(String[] args){
  for(double lat:new double[]{-80,-41,0,41,80})for(int count:new int[]{2,3,100}){
   List<Navigation.Point> points=new ArrayList<>();
   for(int i=0;i<count;i++)points.add(new Navigation.Point(lat+i*.0005,-29,"Rota",i+1==count?4:3));
   emit(RouteBinary.encode(points));
  }
  for(int direction:new int[]{-1,1})for(double lat:new double[]{-41,0,41}){
   emit(RouteBinary.encode(Arrays.asList(new Navigation.Point(lat,29,"Başla",3),new Navigation.Point(lat+.0005,29,"Dön",direction<0?1:2),new Navigation.Point(lat+.0005,29+direction*.0007,"Varış",4))));
  }
 }
 private static void emit(byte[] data){StringBuilder s=new StringBuilder();for(byte b:data)s.append(String.format(Locale.ROOT,"%02x",b&255));System.out.println(s);}
}
