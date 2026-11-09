import type { ReactNode } from 'react';
export default function Modal({children,onClose,title}:{children:ReactNode;onClose:()=>void;title:string}){return <div className="shade" onMouseDown={e=>e.target===e.currentTarget&&onClose()}><section className="modal"><button className="close" onClick={onClose}>×</button><h2>{title}</h2>{children}</section></div>}
