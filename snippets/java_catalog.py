from __future__ import annotations

from snippets.common import source


JAVA_EXAMPLES: dict[str, dict[str, str]] = {
    "srp": {
        "bad": source("""
            class Main {
                static class Invoice {
                    double amount;
                    Invoice(double amount){this.amount=amount;}
                    double total(){return amount*1.18;}
                    String html(){return "<p>Total: "+total()+"</p>";}
                    void save(){System.out.println("saving invoice to database");}
                }
                public static void main(String[] args){
                    Invoice invoice=new Invoice(100);
                    System.out.println(invoice.html());
                    invoice.save();
                }
            }
        """),
        "good": source("""
            class Main {
                static class Invoice {double amount;Invoice(double amount){this.amount=amount;}}
                static class Calculator {double total(Invoice invoice){return invoice.amount*1.18;}}
                static class HtmlFormatter {String format(double total){return "<p>Total: "+total+"</p>";}}
                static class Repository {void save(Invoice invoice){System.out.println("saving invoice to database");}}
                public static void main(String[] args){
                    Invoice invoice=new Invoice(100);
                    double total=new Calculator().total(invoice);
                    System.out.println(new HtmlFormatter().format(total));
                    new Repository().save(invoice);
                }
            }
        """),
    },
    "ocp": {
        "bad": source("""
            class Main {
                static double total(double amount,String type){
                    if(type.equals("fixed"))return amount-5;
                    if(type.equals("percentage"))return amount*.9;
                    return amount;
                }
                public static void main(String[] args){System.out.println(total(100,"percentage"));}
            }
        """),
        "good": source("""
            class Main {
                interface DiscountPolicy {double apply(double amount);}
                static class FixedDiscount implements DiscountPolicy {public double apply(double a){return a-5;}}
                static class PercentageDiscount implements DiscountPolicy {public double apply(double a){return a*.9;}}
                static class Checkout {DiscountPolicy policy;Checkout(DiscountPolicy p){policy=p;}
                    double total(double amount){return policy.apply(amount);}
                }
                public static void main(String[] args){System.out.println(new Checkout(new PercentageDiscount()).total(100));}
            }
        """),
    },
    "lsp": {
        "bad": source("""
            class Main {
                static class Bird {String fly(){return "flying";}}
                static class Sparrow extends Bird {}
                static class Penguin extends Bird {String fly(){throw new IllegalStateException("penguins cannot fly");}}
                public static void main(String[] args){
                    for(Bird bird:new Bird[]{new Sparrow(),new Penguin()}){
                        try{System.out.println(bird.fly());}catch(Exception error){System.out.println("substitution failed: "+error.getMessage());}
                    }
                }
            }
        """),
        "good": source("""
            class Main {
                static class Bird {String move(){return "moving";}}
                static class FlyingBird extends Bird {String fly(){return "flying";}}
                static class Sparrow extends FlyingBird {}
                static class Penguin extends Bird {String move(){return "swimming";}}
                public static void main(String[] args){System.out.println(new Sparrow().fly());System.out.println(new Penguin().move());}
            }
        """),
    },
    "isp": {
        "bad": source("""
            class Main {
                interface Worker {String work();String eat();}
                static class Robot implements Worker {
                    public String work(){return "robot working";}
                    public String eat(){throw new IllegalStateException("robot cannot eat");}
                }
                public static void main(String[] args){Robot robot=new Robot();System.out.println(robot.work());
                    try{robot.eat();}catch(Exception error){System.out.println(error.getMessage());}}
            }
        """),
        "good": source("""
            class Main {
                interface Workable {String work();}
                interface Eatable {String eat();}
                static class Robot implements Workable {public String work(){return "robot working";}}
                static class Human implements Workable,Eatable {
                    public String work(){return "human working";}
                    public String eat(){return "human eating";}
                }
                public static void main(String[] args){System.out.println(new Robot().work());System.out.println(new Human().eat());}
            }
        """),
    },
    "dip": {
        "bad": source("""
            class Main {
                static class MySqlRepository {void save(String user){System.out.println("saved to MySQL "+user);}}
                static class UserService {
                    MySqlRepository repository=new MySqlRepository();
                    void register(String user){repository.save(user);}
                }
                public static void main(String[] args){new UserService().register("Madhu");}
            }
        """),
        "good": source("""
            import java.util.*;
            class Main {
                interface UserRepository {void save(String user);}
                static class MySqlRepository implements UserRepository {public void save(String user){System.out.println("saved to MySQL "+user);}}
                static class MemoryRepository implements UserRepository {
                    List<String> values=new ArrayList<>();
                    public void save(String user){values.add(user);System.out.println("saved in memory "+user);}
                }
                static class UserService {
                    UserRepository repository;UserService(UserRepository repository){this.repository=repository;}
                    void register(String user){repository.save(user);}
                }
                public static void main(String[] args){
                    new UserService(new MySqlRepository()).register("Madhu");
                    new UserService(new MemoryRepository()).register("TestUser");
                }
            }
        """),
    },
}


def java_example(principle_id: str, variant: str) -> str:
    return JAVA_EXAMPLES[principle_id][variant]
