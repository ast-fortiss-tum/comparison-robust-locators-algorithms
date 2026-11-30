package robulanew;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.LinkedList;
import java.util.List;
import java.util.Set;
import robulanew.Utils.*;
import robulanew.XPathGeneratorUtil.*;
import robulanew.AlgorithmSettings;
import robulanew.ElementInfo;
import robulanew.XPathInfo;
import robulanew.EuristicXPath;
import org.jdom2.Attribute;
import org.jdom2.Document;
import org.jdom2.Element;
import org.jdom2.filter.Filters;
import org.jdom2.xpath.XPathExpression;
import org.jdom2.xpath.XPathFactory;
import org.jdom2.xpath.XPathHelper;

public class XPathGeneratorUtil {

    public static String getIDXPath(Element element) {
        if (element == null) {
            return "";
        }

        // Use ID if present
        String id = element.getAttributeValue("id");
        if (id != null) {
            return "//*[@id='" + id + "']";
        }

        Element parent = element.getParentElement();
        if (parent == null) {
            return "/" + element.getName();
        }

        // Find index among siblings with same name
        int index = 1;
        for (Element sibling : parent.getChildren(element.getName())) {
            if (sibling == element) {
                break;
            }
            index++;
        }

        return getIDXPath(parent) + "/" + element.getName() + "[" + index + "]";
    }

    public static String getSeleniumIDEXPath(Element element, Document document) {
        if (element == null) return "";

        String tag = element.getName();

        // Strategy 1: Unique ID
        String id = element.getAttributeValue("id");
        if (id != null && isUniqueAttribute("id", id, document)) {
            return "//*[@id='" + id + "']";
        }

        // Strategy 2: Common unique attributes
        List<String> attrs = List.of("name", "type", "role", "title", "aria-label", "placeholder");
        for (String attrName : attrs) {
            String value = element.getAttributeValue(attrName);
            if (value != null && isUniqueAttribute(attrName, value, document)) {
                return "//" + tag + "[@" + attrName + "=" + quoteXPathLiteral(value) + "]";
            }
        }

        // Strategy 3: Text content
        String text = element.getTextNormalize().replaceAll("\\s+", " ").trim();
        if (!text.isEmpty() && isUniqueText(tag, text, document)) {
            return "//" + tag + "[contains(normalize-space(text()), " + quoteXPathLiteral(text) + ")]";
        }

        // Strategy 4: Single class name
        String classAttr = element.getAttributeValue("class");
        if (classAttr != null && classAttr.split("\\s+").length == 1 &&
                isUniqueAttribute("class", classAttr, document)) {
            return "//" + tag + "[@class=" + quoteXPathLiteral(classAttr) + "]";
        }

        // Strategy 5: Fallback to indexed XPath
        int index = 1;
        Element parent = element.getParentElement();
        if (parent != null) {
            List<Element> siblings = parent.getChildren(tag);
            for (Element sibling : siblings) {
                if (sibling == element) break;
                index++;
            }
        }

        return "//" + tag + "[" + index + "]";
    }

    /**
     * Montoto et al., "Automated browsing in AJAX websites", Data & Knowledge Engineering 70(3), 2011, Sec. 3.2.1, Fig. 4 (algorithm for identifying target elements).
     * Iterates from the target n to the root. At each node ni: if ni is a leaf with non-empty text, the expression //T[text()=t] + X is tried; if ni is not a leaf,
     * //T + X is tried (a leaf with empty text is not tried bare). Then the attributes of ni are conjuncted one by one in DOM order (together with text() for a leaf):
     * T[a1], T[a1 and a2], ... until the expression uniquely identifies n. If it does not, all the conditions of ni stay in the expression (X = /T[E] + X) and the parent
     * is considered. If the root is reached without uniqueness, the relative position j of n among the nodes matching X is appended: (X)[j].
     * Departures from the paper: the session-id removal of Sec. 3.2.2 is not applied (XPath 1.0 engine without matches(); the pages are static snapshots), the attribute
     * loop runs to k = m (the pseudo-code's k < m would never test the full attribute set), and an empty text is not added as text()="" (it could never match).
     */
    public static String getMontotoXPathBottomUp(Element element, Document document) {
        if (element == null) return "";
        String x = "";                       // X: "/" + step for each level, from the current node down to the target
        Element ni = element;
        while (ni != null) {
            String tag = ni.getName();
            boolean leaf = ni.getChildren().isEmpty();
            String text = leaf ? ni.getText() : "";
            boolean hasText = leaf && !text.trim().isEmpty();
            String textPred = hasText ? "text()=" + quoteXPathLiteral(text) : null;
            if (leaf) {
                if (hasText && uniquelyIdentifies("//" + tag + "[" + textPred + "]" + x, element, document)) return "//" + tag + "[" + textPred + "]" + x;
            } else {
                if (uniquelyIdentifies("//" + tag + x, element, document)) return "//" + tag + x;
            }
            List<String> conds = new ArrayList<>();
            for (Attribute attr : ni.getAttributes()) {
                conds.add("@" + attr.getName() + "=" + quoteXPathLiteral(attr.getValue()));
                List<String> e = new ArrayList<>(conds);
                if (hasText) e.add(textPred);
                String expr = "//" + tag + "[" + String.join(" and ", e) + "]" + x;
                if (uniquelyIdentifies(expr, element, document)) return expr;
            }
            List<String> e = new ArrayList<>(conds);
            if (hasText) e.add(textPred);
            x = "/" + tag + (e.isEmpty() ? "" : "[" + String.join(" and ", e) + "]") + x;   // all the conditions of ni stay in the expression
            ni = ni.getParentElement();
        }
        // root reached without a unique expression: relative position of n among the nodes matching X
        try {
            List<Element> found = XPathFactory.instance().compile("/" + x, Filters.element()).evaluate(document);
            int j = found.indexOf(element) + 1;
            if (j > 0) return "(/" + x + ")[" + j + "]";
        } catch (RuntimeException ex) { /* fall through */ }
        return XPathHelper.getAbsolutePath(element).toString();
    }

    private static boolean uniquelyIdentifies(String xpath, Element target, Document document) {
        try {
            List<Element> found = XPathFactory.instance().compile(xpath, Filters.element()).evaluate(document);
            return found.size() == 1 && found.get(0) == target;
        } catch (RuntimeException ex) {
            return false;
        }
    }

    public static String getMontotoXPath(Element element, Document document) {
        if (element == null) return "";

        String tag = element.getName();

        List<Attribute> attributes = element.getAttributes();
        Set<String> blacklist = Set.of(
                "style", "href", "src", "onclick", "onload", "xmlns", "xmlns:xlink", "tile?apikey", "data-galink",
                "srcset", "data-src", "data-srcset", "data-original", "data-ga-action", "data-analytics", "data-tracking",
                "data-testid", "data-widget", "integrity", "crossorigin", "referrerpolicy", "ping"
        );

        List<String> predicates = new ArrayList<>();
        for (Attribute attr : attributes) {
            String name = attr.getName();
            String value = attr.getValue().trim();
            if (!blacklist.contains(name) && !value.isEmpty()) {
                predicates.add("@" + name + "=" + quoteXPathLiteral(value));
            }
        }

        if (!predicates.isEmpty()) {
            return "//" + tag + "[" + String.join(" and ", predicates) + "]";
        } else {
            // Fallback: absolute path
            return XPathHelper.getAbsolutePath(element).toString();
        }
    }

    private static String quoteXPathLiteral(String value) {
        if (value.contains("'") && value.contains("\"")) {
            String[] parts = value.split("(?=['\"])");
            List<String> quotedParts = new ArrayList<>();
            for (String part : parts) {
                if (part.equals("'")) {
                    quotedParts.add("\"'\"");
                } else if (part.equals("\"")) {
                    quotedParts.add("'\"'");
                } else {
                    quotedParts.add("'" + part + "'");
                }
            }
            return "concat(" + String.join(",", quotedParts) + ")";
        } else if (value.contains("'")) {
            return "\"" + value + "\"";
        } else {
            return "'" + value + "'";
        }
    }

    private static boolean isUniqueAttribute(String attr, String value, Document document) {
        String xpathExpr = "//*[@" + attr + "=" + quoteXPathLiteral(value) + "]";
        XPathExpression<Element> expr = XPathFactory.instance().compile(xpathExpr, Filters.element());
        List<Element> matches = expr.evaluate(document);
        return matches.size() == 1;
    }

    private static boolean isUniqueText(String tag, String text, Document document) {
        String xpathExpr = "//" + tag + "[normalize-space(text())=" + quoteXPathLiteral(text) + "]";
        XPathExpression<Element> expr = XPathFactory.instance().compile(xpathExpr, Filters.element());
        List<Element> matches = expr.evaluate(document);
        return matches.size() == 1;
    }

}

