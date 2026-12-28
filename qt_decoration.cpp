/* Material 3 dark Wayland window decorations with Veme traffic lights for Qt 6.
 *
 * Qt 6's built-in "adwaita" decoration draws hard-coded grey circles and icon
 * theme glyphs. Setting QT_WAYLAND_DECORATION=veme loads this plugin so Qt 6
 * Wayland apps (such as Stacer) match Veme's GTK 3 and GTK 4 title bars. */
#include <QtWaylandClient/private/qwaylandabstractdecoration_p.h>
#include <QtWaylandClient/private/qwaylanddecorationplugin_p.h>
#include <QtWaylandClient/private/qwaylandinputdevice_p.h>
#include <QtWaylandClient/private/qwaylandwindow_p.h>

#include <QtCore/QDateTime>
#include <QtCore/QEvent>
#include <QtCore/QList>
#include <QtCore/QRectF>
#include <QtCore/QStringList>
#include <QtDBus/QDBusArgument>
#include <QtDBus/QDBusConnection>
#include <QtDBus/QDBusMessage>
#include <QtDBus/QDBusPendingCallWatcher>
#include <QtDBus/QDBusPendingReply>
#include <QtDBus/QDBusVariant>
#include <QtGui/QColor>
#include <QtGui/QCursor>
#include <QtGui/QFont>
#include <QtGui/QFontMetrics>
#include <QtGui/QPainter>
#include <QtGui/QPainterPath>
#include <QtGui/QPen>
#include <QtGui/QStaticText>
#include <QtGui/QWindow>

namespace {

enum class ButtonKind {
    None,
    Close,
    Minimize,
    Maximize,
};

struct ButtonInfo {
    ButtonKind kind;
    QRectF hitRect;
    QPointF center;
};

constexpr int kTitlebarHeight = 36;
constexpr int kShadowMargin = 10;
constexpr int kResizeBorder = 5;
constexpr qreal kCornerRadius = 12.0;
constexpr qreal kLightRadius = 5.75;
constexpr qreal kButtonStep = 22.0;
constexpr qreal kButtonHitW = 20.0;
constexpr qreal kButtonHitH = 24.0;
constexpr qreal kEdgePadding = 12.0;

QColor buttonColor(ButtonKind kind, bool hovered, bool pressed)
{
    QColor c;
    switch (kind) {
    case ButtonKind::Close:
        c = hovered ? QColor("#ff817b") : QColor("#ff5f57");
        break;
    case ButtonKind::Minimize:
        c = hovered ? QColor("#ffb642") : QColor("#ff9f0a");
        break;
    case ButtonKind::Maximize:
        c = hovered ? QColor("#53db68") : QColor("#28c840");
        break;
    case ButtonKind::None:
        return {};
    }
    if (pressed) {
        c.setRgbF(c.redF() * 0.75f, c.greenF() * 0.75f, c.blueF() * 0.75f, c.alphaF());
    }
    return c;
}

void drawButtonGlyph(QPainter &p, ButtonKind kind, const QPointF &center)
{
    // Match build_veme.py's 14x14 SVG grid, 1.4 px stroke, #271d22 ink.
    p.save();
    QPen pen(QColor("#271d22"), 1.4, Qt::SolidLine, Qt::RoundCap, Qt::RoundJoin);
    p.setPen(pen);
    p.setBrush(Qt::NoBrush);
    p.translate(center.x() - 7.0, center.y() - 7.0);
    switch (kind) {
    case ButtonKind::Close:
        p.drawLine(QPointF(4.5, 4.5), QPointF(9.5, 9.5));
        p.drawLine(QPointF(9.5, 4.5), QPointF(4.5, 9.5));
        break;
    case ButtonKind::Minimize:
        p.drawLine(QPointF(4.0, 7.0), QPointF(10.0, 7.0));
        break;
    case ButtonKind::Maximize:
        p.drawRect(QRectF(4.5, 4.5, 5.0, 5.0));
        break;
    case ButtonKind::None:
        break;
    }
    p.restore();
}

QList<ButtonKind> parseButtonSide(const QString &side)
{
    QList<ButtonKind> out;
    const QStringList tokens = side.split(QLatin1Char(','), Qt::SkipEmptyParts);
    for (const QString &raw : tokens) {
        const QString token = raw.trimmed().toLower();
        if (token == QLatin1String("close"))
            out.append(ButtonKind::Close);
        else if (token == QLatin1String("minimize"))
            out.append(ButtonKind::Minimize);
        else if (token == QLatin1String("maximize"))
            out.append(ButtonKind::Maximize);
    }
    return out;
}

QFont parseTitlebarFont(const QString &desc)
{
    // GNOME formats fonts like "Adwaita Sans Bold 11".
    QStringList parts = desc.trimmed().split(QLatin1Char(' '), Qt::SkipEmptyParts);
    int pointSize = 11;
    bool bold = true;
    bool italic = false;

    if (!parts.isEmpty()) {
        bool ok = false;
        int parsed = parts.last().toInt(&ok);
        if (ok && parsed > 0) {
            pointSize = parsed;
            parts.removeLast();
        }
    }

    bold = false;
    while (!parts.isEmpty()) {
        const QString w = parts.last().toLower();
        if (w == QLatin1String("bold") || w == QLatin1String("semibold") ||
            w == QLatin1String("heavy") || w == QLatin1String("black")) {
            bold = true;
            parts.removeLast();
        } else if (w == QLatin1String("medium") || w == QLatin1String("regular") ||
                   w == QLatin1String("book") || w == QLatin1String("light")) {
            parts.removeLast();
        } else if (w == QLatin1String("italic") || w == QLatin1String("oblique")) {
            italic = true;
            parts.removeLast();
        } else {
            break;
        }
    }

    const QString family = parts.isEmpty() ? QStringLiteral("Adwaita Sans") : parts.join(QLatin1Char(' '));
    QFont font(family, pointSize);
    font.setBold(bold);
    font.setItalic(italic);
    return font;
}

} // namespace

namespace QtWaylandClient {

class VemeDecoration : public QWaylandAbstractDecoration
{
    Q_OBJECT
public:
    VemeDecoration();
    ~VemeDecoration() override = default;

    QMargins margins(MarginsType marginsType = Full) const override;
    bool handleMouse(QWaylandInputDevice *inputDevice, const QPointF &local,
                     const QPointF &global, Qt::MouseButtons b,
                     Qt::KeyboardModifiers mods) override;
    bool handleTouch(QWaylandInputDevice *inputDevice, const QPointF &local,
                     const QPointF &global, QEventPoint::State state,
                     Qt::KeyboardModifiers mods) override;

protected:
    void paint(QPaintDevice *device) override;
    bool eventFilter(QObject *obj, QEvent *event) override;

private slots:
    void onSettingChanged(const QString &ns, const QString &key, const QDBusVariant &value);

private:
    bool isMaximized() const;
    bool isFullscreen() const;
    bool isFloating() const;
    int shadowExtent() const;
    QRectF visibleRect() const;
    QList<ButtonInfo> buttons(QRectF *leftBound = nullptr, QRectF *rightBound = nullptr) const;
    ButtonKind buttonAt(const QPointF &local) const;
    Qt::Edges resizeEdgesAt(const QPointF &local) const;
    void applyLayout(const QString &layout);
    void readPortalSetting(const QString &ns, const QString &key);
    void applyCursorShape(QWaylandInputDevice *device, Qt::CursorShape shape);
    void restoreCursor(QWaylandInputDevice *device);
    void triggerButton(ButtonKind kind);
    void toggleMaximize();
    void ensureWindowFilter();

    QList<ButtonKind> m_leftButtons;
    QList<ButtonKind> m_rightButtons{ButtonKind::Close, ButtonKind::Minimize, ButtonKind::Maximize};
    bool m_dark = true;
    QFont m_titleFont{QStringLiteral("Adwaita Sans"), 11, QFont::Bold};

    ButtonKind m_hovered = ButtonKind::None;
    ButtonKind m_pressed = ButtonKind::None;
    qint64 m_lastTitleClickMs = 0;
    bool m_cursorOverridden = false;
    bool m_filterInstalled = false;
};

VemeDecoration::VemeDecoration()
{
    QDBusConnection bus = QDBusConnection::sessionBus();
    bus.connect(QStringLiteral("org.freedesktop.portal.Desktop"),
                QStringLiteral("/org/freedesktop/portal/desktop"),
                QStringLiteral("org.freedesktop.portal.Settings"),
                QStringLiteral("SettingChanged"),
                this,
                SLOT(onSettingChanged(QString,QString,QDBusVariant)));

    readPortalSetting(QStringLiteral("org.gnome.desktop.wm.preferences"),
                      QStringLiteral("button-layout"));
    readPortalSetting(QStringLiteral("org.gnome.desktop.wm.preferences"),
                      QStringLiteral("titlebar-font"));
    readPortalSetting(QStringLiteral("org.freedesktop.appearance"),
                      QStringLiteral("color-scheme"));
}

void VemeDecoration::ensureWindowFilter()
{
    if (m_filterInstalled)
        return;
    if (QWindow *w = window()) {
        w->installEventFilter(this);
        m_filterInstalled = true;
    }
}

void VemeDecoration::readPortalSetting(const QString &ns, const QString &key)
{
    QDBusMessage msg = QDBusMessage::createMethodCall(
        QStringLiteral("org.freedesktop.portal.Desktop"),
        QStringLiteral("/org/freedesktop/portal/desktop"),
        QStringLiteral("org.freedesktop.portal.Settings"),
        QStringLiteral("Read"));
    msg << ns << key;
    QDBusPendingCall call = QDBusConnection::sessionBus().asyncCall(msg);
    auto *watcher = new QDBusPendingCallWatcher(call, this);
    connect(watcher, &QDBusPendingCallWatcher::finished, this, [this, ns, key](QDBusPendingCallWatcher *w) {
        w->deleteLater();
        QDBusPendingReply<QDBusVariant> reply = *w;
        if (!reply.isValid())
            return;
        onSettingChanged(ns, key, reply.value());
    });
}

void VemeDecoration::onSettingChanged(const QString &ns, const QString &key, const QDBusVariant &value)
{
    const bool appearance = ns == QLatin1String("org.freedesktop.appearance");
    if (!appearance && ns != QLatin1String("org.gnome.desktop.wm.preferences"))
        return;
    QVariant inner = value.variant();
    while (inner.canConvert<QDBusVariant>() && inner.userType() == qMetaTypeId<QDBusVariant>())
        inner = inner.value<QDBusVariant>().variant();
    if (appearance) {
        if (key == QLatin1String("color-scheme")) {
            m_dark = inner.toUInt() == 1; // 1 prefers dark; 0 and 2 are light.
            update();
        }
    } else if (key == QLatin1String("button-layout")) {
        const QString layout = inner.toString();
        if (!layout.isEmpty()) {
            applyLayout(layout);
            update();
        }
    } else if (key == QLatin1String("titlebar-font")) {
        const QString fontDesc = inner.toString();
        if (!fontDesc.isEmpty()) {
            m_titleFont = parseTitlebarFont(fontDesc);
            update();
        }
    }
}

void VemeDecoration::applyLayout(const QString &layout)
{
    const int colon = layout.indexOf(QLatin1Char(':'));
    if (colon < 0) {
        m_leftButtons = parseButtonSide(layout);
        m_rightButtons.clear();
    } else {
        m_leftButtons = parseButtonSide(layout.left(colon));
        m_rightButtons = parseButtonSide(layout.mid(colon + 1));
    }
}

bool VemeDecoration::isMaximized() const
{
    QWindow *w = window();
    return w && (w->windowStates() & Qt::WindowMaximized);
}

bool VemeDecoration::isFullscreen() const
{
    QWindow *w = window();
    return w && (w->windowStates() & Qt::WindowFullScreen);
}

bool VemeDecoration::isFloating() const
{
    return !isMaximized() && !isFullscreen();
}

int VemeDecoration::shadowExtent() const
{
    return isFloating() ? kShadowMargin : 0;
}

QMargins VemeDecoration::margins(MarginsType marginsType) const
{
    if (isFullscreen())
        return QMargins(0, 0, 0, 0);

    const int shadow = shadowExtent();
    if (marginsType == ShadowsOnly)
        return QMargins(shadow, shadow, shadow, shadow);
    if (marginsType == ShadowsExcluded)
        return QMargins(0, kTitlebarHeight, 0, 0);
    return QMargins(shadow, kTitlebarHeight + shadow, shadow, shadow);
}

QRectF VemeDecoration::visibleRect() const
{
    const QWindow *w = window();
    if (!w)
        return {};
    const int s = shadowExtent();
    const qreal fullW = w->geometry().width() + 2 * s;
    const qreal fullH = w->geometry().height() + kTitlebarHeight + 2 * s;
    return QRectF(s, s, fullW - 2 * s, fullH - 2 * s);
}

QList<ButtonInfo> VemeDecoration::buttons(QRectF *leftBound, QRectF *rightBound) const
{
    QList<ButtonInfo> list;
    const QRectF vis = visibleRect();
    if (vis.isEmpty())
        return list;

    const Qt::WindowFlags flags = window() ? window()->flags() : Qt::WindowFlags();
    const bool customize = flags.testFlag(Qt::CustomizeWindowHint);
    auto allowed = [flags, customize](ButtonKind k) {
        if (!customize)
            return true;
        switch (k) {
        case ButtonKind::Close:
            return flags.testFlag(Qt::WindowCloseButtonHint);
        case ButtonKind::Minimize:
            return flags.testFlag(Qt::WindowMinimizeButtonHint);
        case ButtonKind::Maximize:
            return flags.testFlag(Qt::WindowMaximizeButtonHint);
        case ButtonKind::None:
            return false;
        }
        return false;
    };

    const qreal cy = vis.top() + kTitlebarHeight / 2.0;

    qreal lx = vis.left() + kEdgePadding + kButtonHitW / 2.0;
    qreal leftEnd = vis.left() + kEdgePadding;
    for (ButtonKind k : m_leftButtons) {
        if (!allowed(k))
            continue;
        QRectF r(lx - kButtonHitW / 2.0, cy - kButtonHitH / 2.0, kButtonHitW, kButtonHitH);
        list.append({k, r, QPointF(lx, cy)});
        leftEnd = r.right();
        lx += kButtonStep;
    }

    QList<ButtonKind> rightAllowed;
    for (ButtonKind k : m_rightButtons) {
        if (allowed(k))
            rightAllowed.append(k);
    }
    qreal rx = vis.right() - kEdgePadding - kButtonHitW / 2.0 -
               qMax(0, int(rightAllowed.size()) - 1) * kButtonStep;
    qreal rightStart = vis.right() - kEdgePadding;
    if (!rightAllowed.isEmpty())
        rightStart = rx - kButtonHitW / 2.0;
    for (ButtonKind k : rightAllowed) {
        QRectF r(rx - kButtonHitW / 2.0, cy - kButtonHitH / 2.0, kButtonHitW, kButtonHitH);
        list.append({k, r, QPointF(rx, cy)});
        rx += kButtonStep;
    }

    if (leftBound)
        *leftBound = QRectF(vis.left(), vis.top(), leftEnd - vis.left(), kTitlebarHeight);
    if (rightBound)
        *rightBound = QRectF(rightStart, vis.top(), vis.right() - rightStart, kTitlebarHeight);
    return list;
}

ButtonKind VemeDecoration::buttonAt(const QPointF &local) const
{
    for (const ButtonInfo &b : buttons()) {
        if (b.hitRect.contains(local))
            return b.kind;
    }
    return ButtonKind::None;
}

Qt::Edges VemeDecoration::resizeEdgesAt(const QPointF &local) const
{
    if (!isFloating())
        return {};
    const QRectF vis = visibleRect();
    const qreal outer = kShadowMargin + kResizeBorder;
    const qreal inner = kResizeBorder;
    Qt::Edges edges;

    if (local.x() <= vis.left() + inner && local.x() >= vis.left() - outer)
        edges |= Qt::LeftEdge;
    else if (local.x() >= vis.right() - inner && local.x() <= vis.right() + outer)
        edges |= Qt::RightEdge;

    if (local.y() <= vis.top() + inner && local.y() >= vis.top() - outer)
        edges |= Qt::TopEdge;
    else if (local.y() >= vis.bottom() - inner && local.y() <= vis.bottom() + outer)
        edges |= Qt::BottomEdge;

    return edges;
}

void VemeDecoration::paint(QPaintDevice *device)
{
    ensureWindowFilter();
    QWindow *w = window();
    if (!w || isFullscreen())
        return;

    const QRectF vis = visibleRect();
    const bool floating = isFloating();
    const bool active = w->isActive();
    const qreal radius = floating ? kCornerRadius : 0.0;

    QPainter p(device);
    p.setRenderHint(QPainter::Antialiasing, true);
    p.setRenderHint(QPainter::TextAntialiasing, true);

    // Clear the backing buffer (especially shadow margin corners).
    p.setCompositionMode(QPainter::CompositionMode_Source);
    p.fillRect(QRectF(0, 0, device->width(), device->height()), Qt::transparent);
    p.setCompositionMode(QPainter::CompositionMode_SourceOver);

    // Match GNOME SSD/Qt decoration geometry: rounded top corners, square bottom.
    auto makeFramePath = [](const QRectF &r, qreal topRadius) {
        QPainterPath path;
        if (topRadius <= 0.0) {
            path.addRect(r);
            return path;
        }
        path.moveTo(r.left(), r.bottom());
        path.lineTo(r.left(), r.top() + topRadius);
        path.quadTo(r.left(), r.top(), r.left() + topRadius, r.top());
        path.lineTo(r.right() - topRadius, r.top());
        path.quadTo(r.right(), r.top(), r.right(), r.top() + topRadius);
        path.lineTo(r.right(), r.bottom());
        path.closeSubpath();
        return path;
    };

    // Soft drop shadow around floating windows.
    if (floating) {
        const qreal s = shadowExtent();
        for (int i = int(s); i >= 1; --i) {
            const qreal t = 1.0 - (i / (s + 1.0));
            const int alpha = int((active ? 34.0 : 18.0) * t * t);
            if (alpha <= 0)
                continue;
            QRectF sr = vis.adjusted(-i, -i + 2.0, i, i + 2.0);
            p.fillPath(makeFramePath(sr, radius + i * 0.65), QColor(0, 0, 0, alpha));
        }
    }

    // Clip title bar to rounded top corners when floating.
    const QRectF titleBox(vis.left(), vis.top(), vis.width(), kTitlebarHeight);
    p.fillPath(makeFramePath(titleBox, radius), m_dark ? QColor("#0e1414") : QColor("#eef5f5"));

    // Title bar bottom divider (matches Veme's GTK3/GTK4 headerbar border).
    QColor line = m_dark ? QColor(210, 238, 240) : QColor(13, 66, 69);
    line.setAlpha(20);
    p.setPen(QPen(line, 1.0));
    p.drawLine(QPointF(vis.left(), vis.top() + kTitlebarHeight - 0.5),
               QPointF(vis.right(), vis.top() + kTitlebarHeight - 0.5));

    // Subtle outer hairline around floating window frame.
    if (floating) {
        line.setAlpha(active ? 32 : 20);
        p.setPen(QPen(line, 1.0));
        p.setBrush(Qt::NoBrush);
        p.drawPath(makeFramePath(vis.adjusted(-0.5, -0.5, 0.5, 0.5), radius + 0.5));
    }

    // Buttons + centered title.
    QRectF leftBound, rightBound;
    const QList<ButtonInfo> btns = buttons(&leftBound, &rightBound);

    for (const ButtonInfo &b : btns) {
        const bool hovered = (m_hovered == b.kind);
        const bool pressed = (m_pressed == b.kind);
        p.setPen(Qt::NoPen);
        p.setBrush(buttonColor(b.kind, hovered, pressed));
        p.drawEllipse(b.center, kLightRadius, kLightRadius);
        if (hovered || pressed)
            drawButtonGlyph(p, b.kind, b.center);
    }

    const QString rawTitle = w->title();
    if (!rawTitle.isEmpty()) {
        p.setFont(m_titleFont);
        if (m_dark)
            p.setPen(active ? QColor("#e7f2f2") : QColor("#c3d4d5"));
        else
            p.setPen(active ? QColor("#10292a") : QColor("#3a5354"));
        const qreal pad = 12.0;
        const qreal availLeft = qMax(vis.left() + pad, leftBound.right() + pad);
        const qreal availRight = qMin(vis.right() - pad, rightBound.left() - pad);
        const qreal sidePad = qMax(availLeft - vis.left(), vis.right() - availRight);
        QRectF textRect(vis.left() + sidePad, vis.top(),
                        qMax(0.0, vis.width() - 2.0 * sidePad), kTitlebarHeight);
        if (textRect.width() > 8.0) {
            const QFontMetrics fm(m_titleFont);
            const QString elided = fm.elidedText(rawTitle, Qt::ElideRight, int(textRect.width()));
            p.drawText(textRect, Qt::AlignCenter | Qt::TextSingleLine, elided);
        }
    }
}

void VemeDecoration::applyCursorShape(QWaylandInputDevice *device, Qt::CursorShape shape)
{
    if (!device || !waylandWindow())
        return;
    QCursor cursor(shape);
    waylandWindow()->applyCursor(device, cursor);
    m_cursorOverridden = true;
}

void VemeDecoration::restoreCursor(QWaylandInputDevice *device)
{
    if (!m_cursorOverridden)
        return;
    if (device && waylandWindow())
        waylandWindow()->restoreMouseCursor(device);
    m_cursorOverridden = false;
}

void VemeDecoration::triggerButton(ButtonKind kind)
{
    QWindow *w = window();
    if (!w)
        return;
    switch (kind) {
    case ButtonKind::Close:
        w->close();
        break;
    case ButtonKind::Minimize:
        w->showMinimized();
        break;
    case ButtonKind::Maximize:
        toggleMaximize();
        break;
    case ButtonKind::None:
        break;
    }
}

void VemeDecoration::toggleMaximize()
{
    QWindow *w = window();
    if (!w)
        return;
    if (isMaximized())
        w->showNormal();
    else
        w->showMaximized();
}

bool VemeDecoration::handleMouse(QWaylandInputDevice *inputDevice, const QPointF &local,
                                 const QPointF &global, Qt::MouseButtons b,
                                 Qt::KeyboardModifiers mods)
{
    Q_UNUSED(global);
    Q_UNUSED(mods);
    ensureWindowFilter();

    const bool leftClick = isLeftClicked(b);
    const bool leftRelease = isLeftReleased(b);
    const bool rightClick = isRightClicked(b);
    const QRectF vis = visibleRect();
    const QRectF titleRect(vis.left(), vis.top(), vis.width(), kTitlebarHeight);

    const ButtonKind hit = buttonAt(local);
    const Qt::Edges edges = (hit == ButtonKind::None) ? resizeEdgesAt(local) : Qt::Edges();

    bool needUpdate = false;
    if (hit != m_hovered) {
        m_hovered = hit;
        needUpdate = true;
    }

    if (leftClick) {
        if (hit != ButtonKind::None) {
            m_pressed = hit;
            needUpdate = true;
        } else if (edges) {
            m_pressed = ButtonKind::None;
            m_hovered = ButtonKind::None;
            setMouseButtons(b);
            startResize(inputDevice, edges, b);
            return true;
        } else if (titleRect.contains(local)) {
            const qint64 now = QDateTime::currentMSecsSinceEpoch();
            if (now - m_lastTitleClickMs < 350) {
                m_lastTitleClickMs = 0;
                setMouseButtons(b);
                toggleMaximize();
                return true;
            }
            m_lastTitleClickMs = now;
            setMouseButtons(b);
            startMove(inputDevice, b);
            return true;
        }
    } else if (leftRelease) {
        if (m_pressed != ButtonKind::None) {
            const ButtonKind trigger = (m_pressed == hit) ? m_pressed : ButtonKind::None;
            m_pressed = ButtonKind::None;
            needUpdate = true;
            setMouseButtons(b);
            if (trigger != ButtonKind::None)
                triggerButton(trigger);
            return true;
        }
    } else if (rightClick && titleRect.contains(local) && hit == ButtonKind::None) {
        setMouseButtons(b);
        showWindowMenu(inputDevice);
        return true;
    }

    // Update cursor for buttons / resize edges.
    if (hit != ButtonKind::None) {
        applyCursorShape(inputDevice, Qt::PointingHandCursor);
    } else if (edges == (Qt::LeftEdge | Qt::TopEdge) || edges == (Qt::RightEdge | Qt::BottomEdge)) {
        applyCursorShape(inputDevice, Qt::SizeFDiagCursor);
    } else if (edges == (Qt::RightEdge | Qt::TopEdge) || edges == (Qt::LeftEdge | Qt::BottomEdge)) {
        applyCursorShape(inputDevice, Qt::SizeBDiagCursor);
    } else if (edges & (Qt::LeftEdge | Qt::RightEdge)) {
        applyCursorShape(inputDevice, Qt::SizeHorCursor);
    } else if (edges & (Qt::TopEdge | Qt::BottomEdge)) {
        applyCursorShape(inputDevice, Qt::SizeVerCursor);
    } else if (titleRect.contains(local)) {
        applyCursorShape(inputDevice, Qt::ArrowCursor);
    } else {
        restoreCursor(inputDevice);
    }

    if (needUpdate)
        update();

    setMouseButtons(b);
    return (hit != ButtonKind::None) || bool(edges) || titleRect.contains(local);
}

bool VemeDecoration::handleTouch(QWaylandInputDevice *inputDevice, const QPointF &local,
                                 const QPointF &global, QEventPoint::State state,
                                 Qt::KeyboardModifiers mods)
{
    Q_UNUSED(global);
    Q_UNUSED(mods);
    if (state != QEventPoint::Pressed)
        return false;

    const ButtonKind hit = buttonAt(local);
    if (hit != ButtonKind::None) {
        triggerButton(hit);
        return true;
    }
    const Qt::Edges edges = resizeEdgesAt(local);
    if (edges) {
        startResize(inputDevice, edges, Qt::LeftButton);
        return true;
    }
    const QRectF vis = visibleRect();
    if (QRectF(vis.left(), vis.top(), vis.width(), kTitlebarHeight).contains(local)) {
        startMove(inputDevice, Qt::LeftButton);
        return true;
    }
    return false;
}

bool VemeDecoration::eventFilter(QObject *obj, QEvent *event)
{
    if (obj == window()) {
        switch (event->type()) {
        case QEvent::Leave:
            if (m_hovered != ButtonKind::None || m_pressed != ButtonKind::None) {
                m_hovered = ButtonKind::None;
                m_pressed = ButtonKind::None;
                update();
            }
            break;
        case QEvent::FocusIn:
        case QEvent::FocusOut:
        case QEvent::WindowStateChange:
        case QEvent::WindowTitleChange:
            update();
            break;
        default:
            break;
        }
    }
    return QWaylandAbstractDecoration::eventFilter(obj, event);
}

class VemeDecorationPlugin : public QWaylandDecorationPlugin
{
    Q_OBJECT
    Q_PLUGIN_METADATA(IID QWaylandDecorationFactoryInterface_iid FILE "veme_decoration.json")
public:
    QWaylandAbstractDecoration *create(const QString &key, const QStringList &paramList) override
    {
        Q_UNUSED(paramList);
        if (key.compare(QLatin1String("veme"), Qt::CaseInsensitive) == 0)
            return new VemeDecoration();
        return nullptr;
    }
};

} // namespace QtWaylandClient

#include "qt_decoration.moc"
