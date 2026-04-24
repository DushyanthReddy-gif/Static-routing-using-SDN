
# Run with: python3.8 pox.py log.level --DEBUG ext.controller

from pox.core import core
from pox.lib.util import dpidToStr
import pox.openflow.libopenflow_01 as of
from pox.lib.addresses import EthAddr, IPAddr

log = core.getLogger()

# ─────────────────────────────────────────────
#  Topology constants
#  h1 (10.0.0.1, mac 00:00:00:00:00:01) ── s1 ── s2 ── s3 ── h2 (10.0.0.2, mac 00:00:00:00:00:02)
#
#  Port layout (confirmed from topo.py addLink order):
#   s1: port1=h1,  port2=s2
#   s2: port1=s1,  port2=s3
#   s3: port1=s2,  port2=h2
# ─────────────────────────────────────────────

DPID_S1 = 1
DPID_S2 = 2
DPID_S3 = 3

H1_MAC = EthAddr('00:00:00:00:00:01')
H2_MAC = EthAddr('00:00:00:00:00:02')
H1_IP  = IPAddr('10.0.0.1')
H2_IP  = IPAddr('10.0.0.2')

def install_flow(connection, src_mac, dst_mac, out_port, priority=100):
    """Install a single L2 flow rule: match src+dst MAC → output port."""
    msg = of.ofp_flow_mod()
    msg.priority = priority
    msg.match.dl_src = src_mac
    msg.match.dl_dst = dst_mac
    msg.actions.append(of.ofp_action_output(port=out_port))
    connection.send(msg)
    log.info(f"  Installed: {src_mac}→{dst_mac}  out_port={out_port}  on dpid={connection.dpid}")

def install_arp_handler(connection, out_port):
    """Flood ARP on a specific port (not broadcast flood — targeted)."""
    msg = of.ofp_flow_mod()
    msg.priority = 10
    msg.match.dl_type = 0x0806   # ARP ethertype
    msg.actions.append(of.ofp_action_output(port=out_port))
    connection.send(msg)

class StaticRoutingController(object):

    def __init__(self):
        core.openflow.addListeners(self)
        log.info("Static Routing Controller started — waiting for switches...")

    def _handle_ConnectionUp(self, event):
        dpid = event.dpid
        conn = event.connection
        log.info(f"\n[+] Switch connected: dpid={dpid}")

        if dpid == DPID_S1:
            self._setup_s1(conn)
        elif dpid == DPID_S2:
            self._setup_s2(conn)
        elif dpid == DPID_S3:
            self._setup_s3(conn)
        else:
            log.warning(f"Unknown switch dpid={dpid}, ignoring.")

    # ── S1: h1 on port1, s2 on port2 ──────────────────────
    def _setup_s1(self, conn):
        log.info("  Configuring S1...")
        # h1→h2: forward to s2 (port 2)
        install_flow(conn, H1_MAC, H2_MAC, out_port=2)
        # h2→h1: deliver to h1 (port 1)
        install_flow(conn, H2_MAC, H1_MAC, out_port=1)
        # ARP: flood toward s2 for ARP requests coming from h1
        self._install_arp_flood(conn, in_port=1, out_port=2)
        self._install_arp_flood(conn, in_port=2, out_port=1)
        log.info("  S1 configured ✓")

    # ── S2: s1 on port1, s3 on port2 ──────────────────────
    def _setup_s2(self, conn):
        log.info("  Configuring S2...")
        # h1→h2: forward to s3 (port 2)
        install_flow(conn, H1_MAC, H2_MAC, out_port=2)
        # h2→h1: forward to s1 (port 1)
        install_flow(conn, H2_MAC, H1_MAC, out_port=1)
        self._install_arp_flood(conn, in_port=1, out_port=2)
        self._install_arp_flood(conn, in_port=2, out_port=1)
        log.info("  S2 configured ✓")

    # ── S3: s2 on port1, h2 on port2 ──────────────────────
    def _setup_s3(self, conn):
        log.info("  Configuring S3...")
        # h1→h2: deliver to h2 (port 2)
        install_flow(conn, H1_MAC, H2_MAC, out_port=2)
        # h2→h1: forward to s2 (port 1)
        install_flow(conn, H2_MAC, H1_MAC, out_port=1)
        self._install_arp_flood(conn, in_port=1, out_port=2)
        self._install_arp_flood(conn, in_port=2, out_port=1)
        log.info("  S3 configured ✓")

    def _install_arp_flood(self, conn, in_port, out_port):
        """Forward ARP packets arriving on in_port out through out_port."""
        msg = of.ofp_flow_mod()
        msg.priority = 200           # Higher than data flows so ARP is handled first
        msg.match.dl_type = 0x0806   # ARP
        msg.match.in_port = in_port
        msg.actions.append(of.ofp_action_output(port=out_port))
        conn.send(msg)

def launch():
    core.registerNew(StaticRoutingController)
