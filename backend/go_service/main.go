package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"net/http"
	"sync"
	"time"

	"github.com/gorilla/websocket"
	"github.com/pion/rtcp"
	"github.com/pion/webrtc/v3"
)

// Config
var (
	addr = flag.String("addr", ":8081", "http service address")
	upgrader = websocket.Upgrader{
		CheckOrigin: func(r *http.Request) bool { return true },
	}
)

// Signaling Message Types
const (
	TypeOffer     = "offer"
	TypeAnswer    = "answer"
	TypeCandidate = "ice_candidate"
)

// Message represents a signaling message
type Message struct {
	Type string `json:"type"`
	Data string `json:"data"` // SDP or Candidate string
}

// Peer represents a connected client
type Peer struct {
	conn *webrtc.PeerConnection
	ws   *websocket.Conn
	mu   sync.Mutex
}

func main() {
	flag.Parse()

	http.HandleFunc("/ws", echoHandler)

	log.Printf("🚀 Pion Media Service running on %s", *addr)
	log.Fatal(http.ListenAndServe(*addr, nil))
}

func echoHandler(w http.ResponseWriter, r *http.Request) {
	c, err := upgrader.Upgrade(w, r, nil)
	if err != nil {
		log.Print("upgrade:", err)
		return
	}
	defer c.Close()

	log.Println("New Client Connected")

	// Create PeerConnection
	peerConnection, err := webrtc.NewPeerConnection(webrtc.Configuration{
		ICEServers: []webrtc.ICEServer{
			{
				URLs: []string{"stun:stun.l.google.com:19302"},
			},
		},
	})
	if err != nil {
		log.Println("PC create error:", err)
		return
	}
	defer peerConnection.Close()

	// Handler for ICE Candidates: Send back to Python/Client
	peerConnection.OnICECandidate(func(i *webrtc.ICECandidate) {
		if i == nil {
			return
		}

		candidateJSON, err := json.Marshal(i.ToJSON())
		if err != nil {
			return
		}

		msg := Message{
			Type: TypeCandidate,
			Data: string(candidateJSON),
		}
		c.WriteJSON(msg)
	})

	// Helper to send Answer
	sendAnswer := func() error {
		answer, err := peerConnection.CreateAnswer(nil)
		if err != nil {
			return err
		}
		if err = peerConnection.SetLocalDescription(answer); err != nil {
			return err
		}

		offerJSON, err := json.Marshal(answer)
		if err != nil {
			return err
		}

		return c.WriteJSON(Message{
			Type: TypeAnswer,
			Data: string(offerJSON),
		})
	}

	// Set up Track handling (Echo logic for now)
	peerConnection.OnTrack(func(track *webrtc.TrackRemote, receiver *webrtc.RTPReceiver) {
		log.Printf("Track has started stream=%v track=%v", track.StreamID(), track.ID())
		
		// Create a local track to send back (Echo)
		localTrack, err := webrtc.NewTrackLocalStaticRTP(track.Codec().RTPCodecCapability, "video", "pion")
		if err != nil {
			log.Println("Track create error:", err)
			return
		}
		
		rtpSender, err := peerConnection.AddTrack(localTrack)
		if err != nil {
			log.Println("Track add error:", err)
			return
		}

		// Read incoming RTCP packets
		go func() {
			rtcpBuf := make([]byte, 1500)
			for {
				if _, _, rtcpErr := rtpSender.Read(rtcpBuf); rtcpErr != nil {
					return
				}
			}
		}()

		// Loop: read from remote, write to local
		rtpBuf := make([]byte, 1400)
		for {
			i, _, readErr := track.Read(rtpBuf)
			if readErr != nil {
				return
			}
			if _, writeErr := localTrack.Write(rtpBuf[:i]); writeErr != nil {
				return
			}
		}
	})

	// Signaling Loop
	for {
		var msg Message
		err := c.ReadJSON(&msg)
		if err != nil {
			log.Println("read:", err)
			break
		}

		switch msg.Type {
		case TypeOffer:
			offer := webrtc.SessionDescription{}
			if err := json.Unmarshal([]byte(msg.Data), &offer); err != nil {
				log.Println("SDP unmarshal error:", err)
				continue
			}
			if err := peerConnection.SetRemoteDescription(offer); err != nil {
				log.Println("SetRemoteDesc error:", err)
				continue
			}
			if err := sendAnswer(); err != nil {
				log.Println("SendAnswer error:", err)
			}

		case TypeCandidate:
			candidate := webrtc.ICECandidateInit{}
			if err := json.Unmarshal([]byte(msg.Data), &candidate); err != nil {
				log.Println("ICE unmarshal error:", err)
				continue
			}
			if err := peerConnection.AddICECandidate(candidate); err != nil {
				log.Println("AddICE error:", err)
			}
		}
	}
}
